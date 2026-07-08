import argparse
import random
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This generator creates a significantly more elaborate SQLite database than the
# minimal one from step-2.  The essential data that leads to the final answer is
# still present but is now embedded inside a richer schema with additional
# (distractor) tables and rows.
# -----------------------------------------------------------------------------


# -------------------------------
# SCHEMA CREATION
# -------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create an augmented schema encompassing multiple tables.

    Tables created:
        segments
            id INTEGER  PRIMARY KEY
            name TEXT   UNIQUE

        goodwill_balances
            id INTEGER PRIMARY KEY AUTOINCREMENT
            segment_id INTEGER  -- FK to segments(id)
            year INTEGER
            carrying_value INTEGER  -- value expressed in whole dollars
            UNIQUE(segment_id, year)

        impairment_losses  -- *distractor* table
            id INTEGER PRIMARY KEY AUTOINCREMENT
            segment_id INTEGER
            year INTEGER
            loss_amount INTEGER  -- positive number representing loss recorded

        intangible_assets  -- *distractor* table with unrelated metrics
            id INTEGER PRIMARY KEY AUTOINCREMENT
            year INTEGER
            asset_type TEXT
            carrying_value INTEGER
    """

    conn.executescript(
        """
        DROP TABLE IF EXISTS intangible_assets;
        DROP TABLE IF EXISTS impairment_losses;
        DROP TABLE IF EXISTS goodwill_balances;
        DROP TABLE IF EXISTS segments;
        
        CREATE TABLE segments (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );

        CREATE TABLE goodwill_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER,
            year INTEGER,
            carrying_value INTEGER,
            UNIQUE(segment_id, year),
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );

        CREATE TABLE impairment_losses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER,
            year INTEGER,
            loss_amount INTEGER,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );

        CREATE TABLE intangible_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            asset_type TEXT,
            carrying_value INTEGER
        );
        """
    )
    conn.commit()


# -------------------------------
# DATA POPULATION HELPERS
# -------------------------------

def insert_segments(conn: sqlite3.Connection):
    segments = [
        (1, "Trading & Investing"),
        (2, "Balance Sheet Management"),
        (3, "Corporate / Other"),
    ]
    conn.executemany("INSERT INTO segments(id, name) VALUES (?, ?);", segments)
    conn.commit()


def insert_goodwill_balances(conn: sqlite3.Connection):
    """Populate goodwill balances for multiple segments.
    Only the Trading & Investing segment contains the crucial data points for
    years 2012 and 2013 that are required to compute the correct answer.
    The remaining data serves as noise.
    """

    data = []

    # Trading & Investing (segment_id = 1) – CRUCIAL VALUES
    data += [
        (1, 2011, 1_934_232),
        (1, 2012, 1_934_232),  # Starting value
        (1, 2013, 1_791_809),  # Ending value (post-impairment)
        (1, 2014, 1_750_000),  # Some random future value
    ]

    # Balance Sheet Management (segment_id = 2) – distractors
    random.seed(42)
    for yr in [2011, 2012, 2013, 2014]:
        data.append((2, yr, random.randint(800_000, 1_200_000)))

    # Corporate / Other (segment_id = 3) – more distractors
    for yr in [2012, 2013]:
        data.append((3, yr, random.randint(50_000, 100_000)))

    conn.executemany(
        "INSERT INTO goodwill_balances(segment_id, year, carrying_value) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def insert_impairment_losses(conn: sqlite3.Connection):
    data = [
        # True impairment for Trading & Investing in 2013 (reflected in narrative)
        (1, 2013, 142_400_000),
        # Random losses for other segments/years (noise)
        (2, 2011, 0),
        (2, 2013, 0),
        (3, 2012, 5_000_000),
    ]
    conn.executemany(
        "INSERT INTO impairment_losses(segment_id, year, loss_amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def insert_intangible_assets(conn: sqlite3.Connection):
    # Completely irrelevant numeric soup to mislead greedy approaches.
    asset_types = ["Customer List", "Brand", "Software", "Licenses"]
    for year in range(2011, 2015):
        for tp in asset_types:
            value = random.randint(50_000, 2_000_000)
            conn.execute(
                "INSERT INTO intangible_assets(year, asset_type, carrying_value) VALUES (?, ?, ?);",
                (year, tp, value),
            )
    conn.commit()


# -------------------------------
# MAIN
# -------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Location of the SQLite DB file to generate",
    )
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(args.output))
    try:
        create_schema(conn)
        insert_segments(conn)
        insert_goodwill_balances(conn)
        insert_impairment_losses(conn)
        insert_intangible_assets(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
