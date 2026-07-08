import argparse
import sqlite3
from pathlib import Path
import random
from datetime import datetime

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a more elaborate sqlite database that models square-footage information
for a company’s facilities.  The schema is intentionally split across multiple
related tables and contains additional, distracting records so that retrieving
information for **United States major facilities as of 2016-12-31** requires a
multi-hop path through the schema.

Schema
------
1. facility_types
       id   INTEGER  PK
       name TEXT     UNIQUE           -- e.g. "owned", "leased", "joint venture"

2. regions
       id   INTEGER  PK
       name TEXT     UNIQUE           -- e.g. "United States", "Europe"

3. reporting_dates
       id          INTEGER  PK
       report_date TEXT     UNIQUE    -- ISO date string (YYYY-MM-DD)

4. facilities
       id            INTEGER  PK
       type_id       INTEGER          -- FK → facility_types(id)
       region_id     INTEGER          -- FK → regions(id)
       date_id       INTEGER          -- FK → reporting_dates(id)
       square_ft_mil REAL             -- value in millions of square feet

The tables are populated with:
  • The four TRUE rows needed to answer the task for 2016-12-31.
  • Equivalent rows for 2015-12-31 and 2017-12-31 (decoys).
  • Additional facility types ("joint venture", "subleased") and regions
    ("Asia", "Europe") with randomly-generated values (more decoys).

This keeps the correct answer reachable but hidden within a much larger,
structurally richer dataset.
"""

def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS facility_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS regions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS reporting_dates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS facilities (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            type_id       INTEGER NOT NULL,
            region_id     INTEGER NOT NULL,
            date_id       INTEGER NOT NULL,
            square_ft_mil REAL    NOT NULL,
            FOREIGN KEY(type_id)   REFERENCES facility_types(id),
            FOREIGN KEY(region_id) REFERENCES regions(id),
            FOREIGN KEY(date_id)   REFERENCES reporting_dates(id)
        );
        """
    )


def _id_lookup(cur: sqlite3.Cursor, table: str, value: str) -> int:
    """Insert value into table if missing and return its id."""
    cur.execute(f"SELECT id FROM {table} WHERE name = ?", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(f"INSERT INTO {table} (name) VALUES (?)", (value,))
    return cur.lastrowid


def _date_id(cur: sqlite3.Cursor, iso_date: str) -> int:
    cur.execute("SELECT id FROM reporting_dates WHERE report_date = ?", (iso_date,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute("INSERT INTO reporting_dates (report_date) VALUES (?)", (iso_date,))
    return cur.lastrowid


def _insert_facility(cur: sqlite3.Cursor, ftype: str, region: str, date: str, sqft: float):
    type_id = _id_lookup(cur, "facility_types", ftype)
    region_id = _id_lookup(cur, "regions", region)
    date_id = _date_id(cur, date)
    cur.execute(
        """
        INSERT INTO facilities (type_id, region_id, date_id, square_ft_mil)
        VALUES (?,?,?,?)
        """,
        (type_id, region_id, date_id, sqft),
    )


def _populate_true_rows(cur: sqlite3.Cursor):
    """Rows that are actually required for the correct answer."""
    data = [
        ("owned",  "United States",  "2016-12-31", 31.5),
        ("owned",  "Other Countries", "2016-12-31", 19.2),
        ("leased", "United States",  "2016-12-31",  2.5),
        ("leased", "Other Countries", "2016-12-31",  7.1),
    ]
    for ftype, region, date, sqft in data:
        _insert_facility(cur, ftype, region, date, sqft)


def _populate_decoy_rows(cur: sqlite3.Cursor):
    """Add extra dates, facility types, regions and random values."""
    rnd = random.Random(42)  # deterministic

    facility_types = ["owned", "leased", "joint venture", "subleased"]
    regions = [
        "United States",
        "Other Countries",
        "Europe",
        "Asia",
    ]
    dates = ["2015-12-31", "2016-12-31", "2017-12-31"]

    # Generate rows except for the already-inserted truthful ones
    for d in dates:
        for ft in facility_types:
            for rg in regions:
                # Skip United States/Other Countries rows for 2016 (already inserted where needed)
                if d == "2016-12-31" and rg in {"United States", "Other Countries"} and ft in {"owned", "leased"}:
                    continue
                sqft = round(rnd.uniform(0.5, 45.0), 1)  # random square footage
                _insert_facility(cur, ft, rg, d, sqft)


def create_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # ensure fresh build each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_true_rows(cur)
    _populate_decoy_rows(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with richer schema")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination sqlite file path")
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    create_database(db_path)


if __name__ == "__main__":
    main()
