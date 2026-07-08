import argparse
import sqlite3
import random
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic (augmented) finance database generator
# -----------------------------------------------------------------------------
# The augmented version is intentionally more complicated than the minimal one
# used in the initial environment.  The data that are actually required to
# answer the target question (average equity-securities revenue for 2014, 2013
# and 2012) are still present, but they are now hidden among several segments,
# categories and many additional, irrelevant rows.
# -----------------------------------------------------------------------------

RNG = random.Random(42)  # deterministic pseudo-random numbers for reproducibility

# Core data that must be present so the correct answer can be derived
REQUIRED_EQUITY_VALUES = {
    2012: 2800.0,
    2013: 3930.0,
    2014: 3813.0,
}

# Helper lists for synthetic / decoy data
SEGMENTS = [
    "investment banking",
    "asset management",
    "investing & lending",  # <-- the relevant segment
    "consumer & wealth management",
]

CATEGORIES_BY_SEGMENT = {
    "investment banking": [
        "advisory",
        "underwriting",
    ],
    "asset management": [
        "management fees",
        "incentive fees",
    ],
    "investing & lending": [
        "equity securities",                 # <-- the relevant category
        "debt securities and loans",
        "other",
    ],
    "consumer & wealth management": [
        "financial advisory fees",
        "private banking loans",
    ],
}

# Years we will create decoy data for
DECOY_YEARS = list(range(2010, 2017))  # 2010-2016 inclusive


# -----------------------------------------------------------------------------
# Database creation helpers
# -----------------------------------------------------------------------------

def create_schema(cursor: sqlite3.Cursor):
    """Create the (augmented) database schema."""
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL UNIQUE
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_categories (
            category_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id   INTEGER NOT NULL,
            name         TEXT NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id),
            UNIQUE(segment_id, name)
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_revenues (
            category_id  INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            value_millions REAL NOT NULL,
            PRIMARY KEY (category_id, year),
            FOREIGN KEY (category_id) REFERENCES revenue_categories(category_id)
        );
        """
    )


def insert_segments_and_categories(conn: sqlite3.Connection):
    """Populate the segments and categories dimension tables."""
    cur = conn.cursor()

    # Insert segments
    segment_ids = {}
    for seg_name in SEGMENTS:
        cur.execute(
            "INSERT OR IGNORE INTO segments (name) VALUES (?);",
            (seg_name,),
        )
        cur.execute("SELECT segment_id FROM segments WHERE name = ?;", (seg_name,))
        segment_ids[seg_name] = cur.fetchone()[0]

    # Insert categories for each segment
    category_ids = {}
    for seg_name, categories in CATEGORIES_BY_SEGMENT.items():
        seg_id = segment_ids[seg_name]
        for cat in categories:
            cur.execute(
                "INSERT OR IGNORE INTO revenue_categories (segment_id, name) VALUES (?, ?);",
                (seg_id, cat),
            )
            cur.execute(
                "SELECT category_id FROM revenue_categories WHERE segment_id = ? AND name = ?;",
                (seg_id, cat),
            )
            category_ids[(seg_name, cat)] = cur.fetchone()[0]

    conn.commit()
    return category_ids  # mapping (segment_name, category_name) -> id


def insert_yearly_revenues(conn: sqlite3.Connection, category_ids: dict):
    """Insert both the required data and a large amount of decoy data."""
    cur = conn.cursor()

    # 1. Insert the REQUIRED equity-securities figures (truthful data)
    equity_cat_id = category_ids[("investing & lending", "equity securities")]
    for year, val in REQUIRED_EQUITY_VALUES.items():
        cur.execute(
            "INSERT OR REPLACE INTO yearly_revenues (category_id, year, value_millions) VALUES (?, ?, ?);",
            (equity_cat_id, year, val),
        )

    # 2. Insert truthful but irrelevant data for other categories within the same segment
    for cat in [
        "debt securities and loans",
        "other",
    ]:
        cat_id = category_ids[("investing & lending", cat)]
        base = RNG.uniform(1500, 2500)  # random starting point
        for yr in REQUIRED_EQUITY_VALUES.keys():
            noise = RNG.uniform(-200, 200)
            cur.execute(
                "INSERT OR REPLACE INTO yearly_revenues (category_id, year, value_millions) VALUES (?, ?, ?);",
                (cat_id, yr, round(base + noise, 1)),
            )

    # 3. Insert a *large* amount of decoy data for other segments and for a broader range of years
    for seg_name, categories in CATEGORIES_BY_SEGMENT.items():
        if seg_name == "investing & lending":
            continue  # we already handled those categories above
        for cat in categories:
            cat_id = category_ids[(seg_name, cat)]
            # Random yet plausible revenue numbers
            start_val = RNG.uniform(500, 5000)
            for yr in DECOY_YEARS:
                drift = (yr - DECOY_YEARS[0]) * RNG.uniform(-100, 120)
                cur.execute(
                    "INSERT OR REPLACE INTO yearly_revenues (category_id, year, value_millions) VALUES (?, ?, ?);",
                    (cat_id, yr, round(start_val + drift + RNG.uniform(-250, 250), 1)),
                )

    conn.commit()


# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn.cursor())
        category_ids = insert_segments_and_categories(conn)
        insert_yearly_revenues(conn, category_ids)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
