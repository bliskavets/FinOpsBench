import argparse
import sqlite3
from pathlib import Path

"""
This script generates a synthetic sqlite database that models the snippet of the
10-K text containing the expected benefit payments table.  The database has a
single table `benefit_payments` with the following columns:
    id                 – primary key
    period             – text label for the period (e.g. a specific year or
                          the string "next 5 years")
    year               – integer four-digit year, NULL if the row represents a
                          multi-year aggregate period
    amount_thousands   – integer amount expressed in thousands of dollars.

Only the information required to answer the question at hand is stored, but a
few additional rows are added to make the environment slightly less trivial.
"""

def generate_db(output_path: Path):
    # Ensure the parent folder exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove pre-existing database, if any, to keep the run idempotent
    if output_path.exists():
        output_path.unlink()

    conn = sqlite3.connect(str(output_path))
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE benefit_payments (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            period            TEXT NOT NULL,
            year              INTEGER,  -- NULL when `period` is an aggregate period
            amount_thousands  INTEGER NOT NULL
        );
        """
    )

    # Core rows needed for the answer
    core_rows = [
        ("2007", 2007, 117),
        ("2008", 2008, 140),
        ("2009", 2009, 203),
        ("2010", 2010, 263),
        ("2011", 2011, 328),
    ]

    # Distractor / supplementary rows
    extra_rows = [
        ("next 5 years", None, 2731),
        ("2012", 2012, 550),
        ("2013", 2013, 610),
    ]

    cur.executemany(
        "INSERT INTO benefit_payments (period, year, amount_thousands) VALUES (?,?,?);",
        core_rows + extra_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))


if __name__ == "__main__":
    main()
