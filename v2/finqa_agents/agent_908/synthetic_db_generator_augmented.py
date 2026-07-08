import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* synthetic SQLite database that models a small
financial data-warehouse.  The schema is deliberately split across several
related tables so that obtaining the required information will require at least
one join.  In addition to the three instruments that are relevant to the
question, we generate a handful of extra instruments and dates that are *not*
needed.  The presence of this additional data – together with the bigger schema
– is intended to make tool design / selection harder for naïve agentic models.

Schema
======
1. instruments
   id          INTEGER  primary-key autoincrement
   name        TEXT     unique, e.g. "amex airline index"
   category    TEXT     free-form sector/category name (index, equity, etc.)

2. dates
   id          INTEGER  primary-key autoincrement
   date_text   TEXT     unique, date as it appears in the scenario (MM/DD/YYYY)

3. instrument_values
   instrument_id  INTEGER   FK → instruments.id
   date_id        INTEGER   FK → dates.id
   value          REAL
   PRIMARY KEY (instrument_id, date_id)

Only the data needed to answer the target question are *guaranteed* to be
accurate.  All other rows are filler noise.
"""

def _prepare_static_dataset() -> Dict[str, Dict[str, float]]:
    """Return a dict[ instrument → dict[ date → value ] ] with deterministic data."""
    base_data = {
        # Instruments that matter for the original question
        "american airlines group inc .": {
            "12/9/2013": 100,
            "12/31/2013": 103,
            "12/31/2014": 219,
            "12/31/2015": 250,
        },
        "amex airline index": {
            "12/9/2013": 100,
            "12/31/2013": 102,
            "6/30/2014": 120,
            "12/31/2014": 152,
            "12/31/2015": 148,
        },
        "s&p 500": {
            "12/9/2013": 100,
            "12/31/2013": 102,
            "12/31/2014": 114,
            "12/31/2015": 110,
        },
        # Extra irrelevant indices / equities (noise)
        "dow jones industrial average": {
            "12/9/2013": 100,
            "12/31/2013": 101,
            "12/31/2014": 109,
            "12/31/2015": 105,
        },
        "nasdaq composite": {
            "12/9/2013": 100,
            "12/31/2013": 103,
            "12/31/2014": 117,
            "12/31/2015": 125,
        },
        "ftse 100": {
            "12/9/2013": 100,
            "12/31/2013": 99,
            "12/31/2014": 95,
            "12/31/2015": 92,
        },
        # An individual airline stock that uses similar dates – more noise
        "delta air lines, inc.": {
            "12/9/2013": 100,
            "12/31/2013": 108,
            "12/31/2014": 160,
            "12/31/2015": 158,
        },
    }
    return base_data


def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # ensure idempotency

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-key constraints for correctness
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE instruments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            category    TEXT
        );

        CREATE TABLE dates (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            date_text  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE instrument_values (
            instrument_id  INTEGER NOT NULL,
            date_id        INTEGER NOT NULL,
            value          REAL    NOT NULL,
            PRIMARY KEY (instrument_id, date_id),
            FOREIGN KEY (instrument_id) REFERENCES instruments(id),
            FOREIGN KEY (date_id) REFERENCES dates(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate the static reference dataset
    # ------------------------------------------------------------------
    static_data = _prepare_static_dataset()

    # Insert instruments
    for name in static_data.keys():
        category = "index" if "index" in name.lower() else "equity"
        cur.execute(
            "INSERT INTO instruments (name, category) VALUES (?, ?)", (name, category)
        )

    # Insert dates (collect unique date strings first)
    all_dates: List[str] = sorted({d for m in static_data.values() for d in m.keys()})
    for date_text in all_dates:
        cur.execute("INSERT INTO dates (date_text) VALUES (?)", (date_text,))

    # Build lookup tables for quick id mapping
    cur.execute("SELECT id, name FROM instruments")
    instrument_id_of = {name: _id for _id, name in cur.fetchall()}

    cur.execute("SELECT id, date_text FROM dates")
    date_id_of = {date: _id for _id, date in cur.fetchall()}

    # Insert values
    rows_to_insert = []
    for instrument, date_map in static_data.items():
        inst_id = instrument_id_of[instrument]
        for date_text, value in date_map.items():
            date_id = date_id_of[date_text]
            rows_to_insert.append((inst_id, date_id, float(value)))

    cur.executemany(
        "INSERT INTO instrument_values (instrument_id, date_id, value) VALUES (?, ?, ?)",
        rows_to_insert,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        "-o",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database should be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
