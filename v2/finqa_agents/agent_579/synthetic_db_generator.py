import argparse
import sqlite3
import os

"""
Synthetic DB Generator (Step 2)
--------------------------------
This script builds a minimal SQLite database that contains **just enough** data to
answer the question:

    "What is our percentage of our interest in the AOSP 2019s mining and
    extraction assets located near Fort McMurray, including the Muskeg River and
    the Jackpine mines?"

Design choices
--------------
1. A single table `asset_interests` is sufficient for this step.  It stores the
   name of the asset, its location, and the percentage interest we hold.
2. To avoid trivial solutions in later stages, we also add a couple of
   irrelevant rows (distractors) with similar-looking asset descriptions but
   different percentages.
3. Column definitions:
      id                  INTEGER PRIMARY KEY
      asset_name          TEXT         – a descriptive name of the asset
      location            TEXT         – a brief location field
      interest_percentage INTEGER      – whole-number percentage of ownership

Running the script will create a database file (default: synthetic_finance.db).
The script is idempotent – if the database file already exists it will be
overwritten to guarantee deterministic contents.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE asset_interests (
            id INTEGER PRIMARY KEY,
            asset_name TEXT NOT NULL,
            location TEXT,
            interest_percentage INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    records = [
        # Relevant row – the only one that leads to the correct answer.
        (
            "AOSP mining and extraction assets (Muskeg River & Jackpine)",
            "Fort McMurray, Alberta",
            20,
        ),
        # Distractor rows with similar wording
        (
            "AOSP upgrader facilities (Scotford)",
            "Fort Saskatchewan, Alberta",
            10,
        ),
        (
            "Athabasca North Project – exploratory blocks",
            "Athabasca region, Alberta",
            35,
        ),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO asset_interests (asset_name, location, interest_percentage) VALUES (?, ?, ?);",
        records,
    )
    conn.commit()


def build_database(db_path: str):
    # Overwrite existing DB to make the run deterministic.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()