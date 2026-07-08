import argparse
import sqlite3
import os

"""
This script builds a minimal SQLite database that contains just enough
information to answer the question:
    "by what percent did the value of reductions increase between 2016 and 2018?"

The relevant information comes from the row "reductions" in the provided table.
We capture that information (and a bit more context) in a table called
`valuation_movements`.

Schema
------
valuation_movements
    year            INTEGER     -- fiscal year of the record
    movement_type   TEXT        -- e.g. "reductions", "increases", etc.
    signed_amount   REAL        -- the amount as it appears in the report (may be negative)
    absolute_amount REAL        -- absolute value of the movement (positive number)

Only three rows are actually required for the question (reductions for 2016,
2017, 2018) but we also add a couple of other rows so the table looks more
realistic and gives room for future extension.
"""

def build_database(path: str):
    # Remove existing DB if it exists so the generator is idempotent
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE valuation_movements (
            year            INTEGER NOT NULL,
            movement_type   TEXT    NOT NULL,
            signed_amount   REAL    NOT NULL,
            absolute_amount REAL    NOT NULL,
            PRIMARY KEY (year, movement_type)
        );
        """
    )

    # Data extracted from the scenario
    rows = [
        # movement_type, year, signed_amount, absolute_amount
        (2016, "reductions",  -10.8,  10.8),
        (2017, "reductions",  -24.8,  24.8),
        (2018, "reductions",  -40.6,  40.6),
        # A few extra movements to make the table look realistic
        (2016, "increases",    24.8,  24.8),
        (2017, "increases",    54.3,  54.3),
        (2018, "increases",    50.8,  50.8),
    ]

    cur.executemany(
        "INSERT INTO valuation_movements(year, movement_type, signed_amount, absolute_amount) VALUES (?,?,?,?);",
        rows,
    )
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for valuation allowance movements.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()
