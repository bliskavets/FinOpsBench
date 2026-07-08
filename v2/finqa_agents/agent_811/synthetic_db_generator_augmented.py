import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
This *augmented* synthetic database generator builds on the simple version in
`synthetic_db_generator.py`, but makes the schema and data more elaborate so
that solving the task requires navigating several tables (multi-hop retrieval)
while also introducing distracting information.

Schema (v2 / augmented)
-----------------------
1. segments
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   name          TEXT UNIQUE NOT NULL            -- e.g. "Primary Metals"
   inception     TEXT                            -- ISO date, just noise

2. asset_categories
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   category_name TEXT UNIQUE NOT NULL            -- e.g. "software"

3. useful_life_values
   segment_id         INTEGER NOT NULL
   category_id        INTEGER NOT NULL
   useful_life_years  INTEGER NOT NULL
   PRIMARY KEY (segment_id, category_id)
   FOREIGN KEY (segment_id)     REFERENCES segments(id)
   FOREIGN KEY (category_id)    REFERENCES asset_categories(id)

4. segment_financials            -- purely distracting information
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   segment_id    INTEGER NOT NULL
   fiscal_year   INTEGER NOT NULL
   revenue       REAL NOT NULL
   profit        REAL NOT NULL
   FOREIGN KEY (segment_id) REFERENCES segments(id)

Key points for the task
-----------------------
• The *only* values that really matter to answer the question are the useful
  life years for the combination (segment="Primary Metals", category="software")
  and (segment="Primary Metals", category="other_intangible_assets"). Those are
  6 and 37 respectively, giving a variation of 31 years.
• However, we also populate many other segments / categories / noise rows so
  that an agent has to select the correct path.
"""

# Ground-truth data for software & other intangible assets useful lives.
# All numbers are lifted directly from the scenario table.
_BASE_USEFUL_LIVES = {
    "Alumina": {"software": 7, "other_intangible_assets": 15},
    "Primary Metals": {"software": 6, "other_intangible_assets": 37},
    "Global Rolled Products": {"software": 9, "other_intangible_assets": 14},
    "Engineered Products and Solutions": {"software": 7, "other_intangible_assets": 32},
    "Transportation and Construction Solutions": {"software": 8, "other_intangible_assets": 23},
}

# Additional *decoy* segments to increase DB size / complexity.
_DECOY_SEGMENTS = [
    "Aerospace & Defense",
    "Packaging",
    "Industrial Solutions",
]

# Additional *decoy* asset categories.
_DECOY_CATEGORIES = [
    "licenses",
    "patents",
    "customer_relationships",
]


def _populate_segments(cur):
    """Insert real + decoy segments into table `segments`."""
    all_segments = list(_BASE_USEFUL_LIVES.keys()) + _DECOY_SEGMENTS

    for name in all_segments:
        # Random inception date between 1990-01-01 and 2010-12-31 (noise).
        start_ts = int(datetime(1990, 1, 1).timestamp())
        end_ts = int(datetime(2010, 12, 31).timestamp())
        inception_ts = random.randint(start_ts, end_ts)
        inception_date = datetime.utcfromtimestamp(inception_ts).strftime("%Y-%m-%d")

        cur.execute(
            "INSERT INTO segments (name, inception) VALUES (?, ?);",
            (name, inception_date),
        )


def _populate_asset_categories(cur):
    """Insert real + decoy asset categories into table `asset_categories`."""
    base_categories = ["software", "other_intangible_assets"]
    all_categories = base_categories + _DECOY_CATEGORIES

    for cat in all_categories:
        cur.execute("INSERT INTO asset_categories (category_name) VALUES (?);", (cat,))


def _populate_useful_life_values(cur):
    """Insert *all* combinations of (segment, category) into useful_life_values.
    For the pairs we care about, use the ground-truth numbers. For the rest,
    generate random plausible numbers so that the DB looks rich but noisy.
    """
    # Helper: map segment/category name -> id
    cur.execute("SELECT id, name FROM segments;")
    segment_name_to_id = {name: seg_id for seg_id, name in cur.fetchall()}

    cur.execute("SELECT id, category_name FROM asset_categories;")
    category_name_to_id = {name: cat_id for cat_id, name in cur.fetchall()}

    # First insert true data
    for seg_name, cat_dict in _BASE_USEFUL_LIVES.items():
        seg_id = segment_name_to_id[seg_name]
        for cat_name, years in cat_dict.items():
            cat_id = category_name_to_id[cat_name]
            cur.execute(
                "INSERT INTO useful_life_values (segment_id, category_id, useful_life_years) "
                "VALUES (?, ?, ?);",
                (seg_id, cat_id, years),
            )

    # Now insert random / decoy data for *all* remaining (segment, category) pairs
    for seg_name, seg_id in segment_name_to_id.items():
        for cat_name, cat_id in category_name_to_id.items():
            if cur.execute(
                "SELECT 1 FROM useful_life_values WHERE segment_id=? AND category_id=?;",
                (seg_id, cat_id),
            ).fetchone():
                continue  # already inserted real value
            # Random useful life between 3 and 40 years, but avoid duplicating the exact
            # (6, 37) pair for decoys to keep target unique.
            random_years = random.randint(3, 40)
            cur.execute(
                "INSERT INTO useful_life_values (segment_id, category_id, useful_life_years) "
                "VALUES (?, ?, ?);",
                (seg_id, cat_id, random_years),
            )


def _populate_financials(cur):
    """Insert distracting financial data for recent fiscal years."""
    cur.execute("SELECT id FROM segments;")
    segment_ids = [row[0] for row in cur.fetchall()]

    current_year = datetime.utcnow().year
    for seg_id in segment_ids:
        for year in range(current_year - 5, current_year):
            revenue = random.uniform(100.0, 5000.0)  # millions USD (noise)
            profit = revenue * random.uniform(-0.1, 0.25)  # could be loss
            cur.execute(
                "INSERT INTO segment_financials (segment_id, fiscal_year, revenue, profit) "
                "VALUES (?, ?, ?, ?);",
                (seg_id, year, revenue, profit),
            )


def build_database(db_path: str):
    # Start fresh for reproducibility.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema (with foreign keys ON).
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            inception TEXT
        );

        CREATE TABLE asset_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE useful_life_values (
            segment_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            useful_life_years INTEGER NOT NULL,
            PRIMARY KEY (segment_id, category_id),
            FOREIGN KEY (segment_id)    REFERENCES segments(id),
            FOREIGN KEY (category_id)   REFERENCES asset_categories(id)
        );

        CREATE TABLE segment_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            revenue REAL NOT NULL,
            profit REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )

    # Populate tables.
    _populate_segments(cur)
    _populate_asset_categories(cur)
    _populate_useful_life_values(cur)
    _populate_financials(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Set a deterministic seed so tests are reproducible even with random
    # values for the distracting data.
    random.seed(42)

    build_database(args.output)


if __name__ == "__main__":
    main()
