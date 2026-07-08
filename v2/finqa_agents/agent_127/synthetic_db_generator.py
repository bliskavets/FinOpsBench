import sqlite3
import argparse

"""
This generator creates a **minimal** SQLite database that is sufficient to
answer the sample question:
    "What was the percentage change in the allowance for loan losses from 2008 to 2009?"

We model only the numbers that are required for the calculation so that later
steps (tools & plans) rely exclusively on the database and *not* on any hard-
wired constants.

The schema – kept deliberately small for the *initial* (non-augmented) version:
-------------------------------------------------------------------------------
Table: loan_loss_allowance
    year                INTEGER  -- Reporting year (e.g. 2009)
    amount_millions     INTEGER  -- Allowance for loan losses *at beginning of year* in millions of USD
                                     (we only store the integer part; the scenario contains whole-million figures)
Primary key is (year).

Only the rows for 2008 and 2009 are inserted because those are the two data
points needed to compute the requested percentage change.  Additional years or
metrics will be added later in the augmented generator.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it exists to make the generator idempotent
    cur.execute("DROP TABLE IF EXISTS loan_loss_allowance")

    # Create the table
    cur.execute(
        """
        CREATE TABLE loan_loss_allowance (
            year            INTEGER PRIMARY KEY,
            amount_millions INTEGER NOT NULL
        )
        """
    )

    # Data sourced from the scenario’s markdown table – amounts are already
    # expressed in millions of USD.
    data = [
        (2008, 16117),   # allowance for loan losses at beginning of year – 2008
        (2009, 29616),   # allowance for loan losses at beginning of year – 2009
    ]

    cur.executemany(
        "INSERT INTO loan_loss_allowance (year, amount_millions) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
