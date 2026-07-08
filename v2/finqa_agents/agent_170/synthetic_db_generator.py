import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a minimal SQLite database that captures the figures necessary to answer
our question:
    "What was the difference in millions of the accumulated benefit obligation
     as of December 31, 2015 versus the projected benefit obligation?"

Schema
======
Table: pension_obligations
    year                INTEGER  -- calendar year of the measurement (e.g. 2015)
    obligation_type     TEXT     -- either 'ABO' or 'PBO'
    amount_million      INTEGER  -- amount in USD millions
A composite primary-key (year, obligation_type) guarantees uniqueness and
makes look-ups fast.

Only the rows that are strictly required to answer the question are inserted.
(Additional decoy data will be added in the *augmented* generator later.)
"""

DDL = """
DROP TABLE IF EXISTS pension_obligations;
CREATE TABLE pension_obligations (
    year             INTEGER NOT NULL,
    obligation_type  TEXT    NOT NULL,
    amount_million   INTEGER NOT NULL,
    PRIMARY KEY (year, obligation_type)
);
"""

ROWS = [
    # year, obligation_type, amount in millions
    (2015, "ABO", 48),
    (2015, "PBO", 49),
    (2016, "ABO", 49),
    (2016, "PBO", 50),
]

def build_db(output_path: Path):
    with sqlite3.connect(output_path) as conn:
        cur = conn.cursor()
        cur.executescript(DDL)
        cur.executemany(
            "INSERT INTO pension_obligations (year, obligation_type, amount_million) VALUES (?, ?, ?);",
            ROWS,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite database file")
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
