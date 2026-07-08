import argparse
import os
import sqlite3
from typing import List, Tuple

"""
This *augmented* DB generator expands on the minimal database created in the
first iteration.  The goal is to insert additional structure (normalised
schema, foreign-key relations) and plenty of extra, distractor data so that an
agent has to perform multiple hops / reasoning steps to arrive at the numbers
needed for the task.

Schema overview
===============
1. regions                – master table of geographic regions
2. commitment_categories   – master table of commitment categories
3. commitment_snapshots    – one row per (as_of_date)
4. commitment_amounts      – fact table with the financial figures

The answer is *still* derivable, but now requires the following logical path:
    snapshot_date -> snapshot_id  -> (category_id, region_code) -> amount_millions

Extra snapshots, regions and categories that are *irrelevant* to the question
are intentionally included to increase complexity.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper data used to seed the DB
# ---------------------------------------------------------------------------

core_categories: List[str] = [
    "commercial and similar letters of credit",
    "one- to four-family residential mortgages",
    "revolving open-end loans secured by one- to four-family residential properties",
    "commercial real estate construction and land development",
    "credit card lines",
    "commercial and other consumer loan commitments",
]

# Add some extra distracting categories (not used in question)
extra_categories: List[str] = [
    "syndicated corporate loans",
    "trade finance off-balance guarantees",
    "non-performing asset purchases",
]

all_categories: List[str] = core_categories + extra_categories

regions: List[Tuple[str, str]] = [
    ("US", "United States"),
    ("OutsideUS", "All regions outside the United States"),
    ("EMEA", "Europe, Middle-East and Africa"),  # distractor region
    ("APAC", "Asia-Pacific"),                    # distractor region
]

# Data for the *core* categories that are actually needed.  Amounts are in USD
# millions – same numbers as in the previous minimal DB.
core_2010_data = [
    ("commercial and similar letters of credit", 1544, 7430),
    ("one- to four-family residential mortgages", 2582, 398),
    ("revolving open-end loans secured by one- to four-family residential properties", 17986, 2948),
    ("commercial real estate construction and land development", 1813, 594),
    ("credit card lines", 573945, 124728),
    ("commercial and other consumer loan commitments", 124142, 86262),
]

core_2009_data = [
    ("commercial and similar letters of credit", 1210, 6001),
    ("one- to four-family residential mortgages", 900, 170),
    ("revolving open-end loans secured by one- to four-family residential properties", 21000, 2900),
    ("commercial real estate construction and land development", 1500, 204),
    ("credit card lines", 640000, 145495),
    ("commercial and other consumer loan commitments", 150000, 107342),
]

# Random placeholder amounts for the extra categories so that an unaware agent
# can be mis-led if it indiscriminately sums *all* categories.
placeholder_amount = 777  # arbitrary dummy value

def create_db(db_path: str = DEFAULT_DB_PATH):
    # Delete previous DB so that repeated runs are idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys (SQLite needs pragma)
    cur.execute("PRAGMA foreign_keys = ON")

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE regions (
            region_code TEXT PRIMARY KEY,
            region_name TEXT NOT NULL
        );

        CREATE TABLE commitment_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE commitment_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_date TEXT UNIQUE NOT NULL -- ISO yyyy-mm-dd
        );

        CREATE TABLE commitment_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id   INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            region_code   TEXT    NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES commitment_snapshots(id) ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES commitment_categories(id) ON DELETE CASCADE,
            FOREIGN KEY (region_code) REFERENCES regions(region_code) ON DELETE CASCADE
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate dimension tables (regions & categories)
    # ---------------------------------------------------------------------
    cur.executemany("INSERT INTO regions (region_code, region_name) VALUES (?,?)", regions)

    for cat in all_categories:
        cur.execute("INSERT INTO commitment_categories (name, description) VALUES (?,?)", (cat, f"Synthetic description for {cat}"))

    # Helper to fetch IDs – keeps rest of the code tidy
    def category_id(name: str) -> int:
        (cid,) = cur.execute("SELECT id FROM commitment_categories WHERE name = ?", (name,)).fetchone()
        return cid

    def snapshot_id(date_str: str) -> int:
        # Upsert-like logic: insert if missing, then return id
        row = cur.execute("SELECT id FROM commitment_snapshots WHERE snapshot_date = ?", (date_str,)).fetchone()
        if row:
            return row[0]
        cur.execute("INSERT INTO commitment_snapshots (snapshot_date) VALUES (?)", (date_str,))
        return cur.lastrowid

    # ------------------------------------------------------------------
    # Insert the *core* data for 2010 and 2009 that are required to
    # compute the answer.
    # ------------------------------------------------------------------
    def insert_amount(date_str: str, cat_name: str, region_code: str, amount: int):
        cur.execute(
            """
            INSERT INTO commitment_amounts (snapshot_id, category_id, region_code, amount_millions)
            VALUES (?,?,?,?)
            """,
            (snapshot_id(date_str), category_id(cat_name), region_code, amount),
        )

    # 2010 snapshot (target)
    for cat_name, us_amt, o_amt in core_2010_data:
        insert_amount("2010-12-31", cat_name, "US", us_amt)
        insert_amount("2010-12-31", cat_name, "OutsideUS", o_amt)

    # 2009 snapshot (distractor but still realistic)
    for cat_name, us_amt, o_amt in core_2009_data:
        insert_amount("2009-12-31", cat_name, "US", us_amt)
        insert_amount("2009-12-31", cat_name, "OutsideUS", o_amt)

    # ------------------------------------------------------------------
    # Insert extra *irrelevant* data to distract naïve reasoning
    # ------------------------------------------------------------------
    extra_dates = ["2010-11-30", "2011-12-31"]
    for dt in extra_dates:
        for cat in extra_categories:
            # Insert into every region for maximal noise
            for rc, _ in regions:
                insert_amount(dt, cat, rc, placeholder_amount)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB with additional structure & distractor data")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Target path for the SQLite database file")
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic DB written to {args.output}")


if __name__ == "__main__":
    main()