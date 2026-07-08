#!/usr/bin/env python3
"""
synthetic_db_generator.py

This script generates a lightweight SQLite data-base containing exactly the
pieces of information that are required to answer the question

    "What percentage of total AFUDC in 2016 accounted for allowance for
     borrowed funds used during construction?"

Schema (minimal for this step)
------------------------------
Table: afudc_data
    id       INTEGER PRIMARY KEY AUTOINCREMENT
    year     INTEGER              -- calendar year
    metric   TEXT                 -- type of AFUDC ("borrowed" / "other")
    amount   REAL                 -- dollar amount (in millions, synthetic)

Only the AFUDC numbers that appear in the scenario for years 2015-2017 are
inserted.  Additional decoy rows will be added later in the augmented version.

Run with:
    python synthetic_db_generator.py --output synthetic_finance.db
"""
import argparse
import sqlite3
import pathlib

# ---------------------------------------------------------------------------
# Hard-coded numeric values lifted from the scenario description
# ---------------------------------------------------------------------------
RAW_DATA = [
    # year, metric, amount
    (2017, "allowance_for_other_funds",     19.0),
    (2017, "allowance_for_borrowed_funds",   8.0),

    (2016, "allowance_for_other_funds",     15.0),
    (2016, "allowance_for_borrowed_funds",   6.0),

    (2015, "allowance_for_other_funds",     13.0),
    (2015, "allowance_for_borrowed_funds",   8.0),
]

# ---------------------------------------------------------------------------
# Main generator routine
# ---------------------------------------------------------------------------

def create_database(path: pathlib.Path):
    """Create the SQLite DB and populate it with the raw AFUDC data."""
    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()
        # For repeatability – drop the table if it already exists
        cur.execute("DROP TABLE IF EXISTS afudc_data;")
        cur.execute(
            """
            CREATE TABLE afudc_data (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                year    INTEGER NOT NULL,
                metric  TEXT    NOT NULL,
                amount  REAL    NOT NULL
            );
            """
        )
        cur.executemany(
            "INSERT INTO afudc_data (year, metric, amount) VALUES (?, ?, ?);",
            RAW_DATA,
        )
        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic AFUDC SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = pathlib.Path(args.output).expanduser().resolve()
    create_database(db_path)
    print(f"Synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()