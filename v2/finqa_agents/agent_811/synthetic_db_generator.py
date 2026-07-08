import argparse
import sqlite3
import os

"""
This script creates a synthetic SQLite database that contains exactly the
information needed to answer the question:
    "What is the variation between the weighted-average useful lives of
     software and other intangible assets by Primary Metals segment, in years?"

Schema
------
Table: useful_lives
    segment_name         TEXT    -- e.g. "Primary Metals"
    asset_category       TEXT    -- "software" | "other_intangible_assets"
    useful_life_years    INTEGER -- weighted-average useful life in years

Each (segment_name, asset_category) pair is unique.

The database purposefully keeps one row per asset category to allow multi-hop
retrieval: first fetch the software value, then the other intangible assets
value, then compute their absolute difference.
"""

# Data taken from the scenario's table
DATA = {
    "Alumina": {
        "software": 7,
        "other_intangible_assets": 15,
    },
    "Primary Metals": {
        "software": 6,
        "other_intangible_assets": 37,
    },
    "Global Rolled Products": {
        "software": 9,
        "other_intangible_assets": 14,
    },
    "Engineered Products and Solutions": {
        "software": 7,
        "other_intangible_assets": 32,
    },
    "Transportation and Construction Solutions": {
        "software": 8,
        "other_intangible_assets": 23,
    },
}


def build_database(db_path: str):
    # Remove existing DB to get a clean slate.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema.
    cur.execute(
        """
        CREATE TABLE useful_lives (
            segment_name TEXT NOT NULL,
            asset_category TEXT NOT NULL,
            useful_life_years INTEGER NOT NULL,
            PRIMARY KEY (segment_name, asset_category)
        );
        """
    )

    # Populate with data.
    rows = [
        (segment, category, years)
        for segment, categories in DATA.items()
        for category, years in categories.items()
    ]
    cur.executemany(
        "INSERT INTO useful_lives (segment_name, asset_category, useful_life_years) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
