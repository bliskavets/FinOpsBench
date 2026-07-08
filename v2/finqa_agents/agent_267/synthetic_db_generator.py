import argparse
import sqlite3
from pathlib import Path

"""
This script generates a small sqlite database that contains the minimum
information required to answer the question:
    "in 2018 as part of the strategic merchandise what was the ratio of the
    grocery to the health and wellness products?"

Only two strategic-merchandise units for the fiscal year 2018 are strictly
required (grocery, health and wellness).  Nevertheless, we also add the third
unit (general merchandise) plus figures for two additional years to introduce
some irrelevant data that an agent will have to bypass later on.

Table layout
============
strategic_unit_sales_percentages
--------------------------------
    id              INTEGER PRIMARY KEY
    unit_name       TEXT               -- e.g. "grocery"
    fiscal_year     INTEGER            -- 2018, 2017, 2016 …
    percentage      REAL               -- percentage of net sales (e.g. 56.0)

The database is created (or overwritten) at the path provided with the
`--output` argument, defaulting to `synthetic_finance.db`.
"""

# ---------------------------------------------------------------------------
# Synthetic data definition
# ---------------------------------------------------------------------------
RAW_DATA = [
    # fiscal year 2018 – this is the ONLY information actually needed later
    ("grocery",               2018, 56.0),
    ("health and wellness",    2018, 11.0),
    ("general merchandise",    2018, 33.0),

    # Extra, potentially distracting rows
    ("grocery",               2017, 56.0),
    ("health and wellness",    2017, 11.0),
    ("general merchandise",    2017, 33.0),

    ("grocery",               2016, 56.0),
    ("health and wellness",    2016, 11.0),
    ("general merchandise",    2016, 33.0),
]


def build_database(db_path: Path):
    # Remove existing file so the script is idempotent
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE strategic_unit_sales_percentages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_name TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            percentage REAL NOT NULL,
            UNIQUE(unit_name, fiscal_year)
        )
        """
    )

    # Populate with synthetic rows
    cur.executemany(
        """
        INSERT INTO strategic_unit_sales_percentages (unit_name, fiscal_year, percentage)
        VALUES (?, ?, ?)
        """,
        RAW_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be created (will be overwritten)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
