import argparse
import sqlite3
import os

"""
This script creates a tiny SQLite database that contains just enough data to
answer the question:
"What was the change in carrying amount reported on the consolidated balance
 sheet in millions from 2008 to 2009?"

The data are stored in a single table `mortgage_loans_summary` with the
following columns:
    metric               TEXT    -- description of the metric
    year                 INTEGER -- calendar year
    amount_millions      INTEGER -- amount expressed in millions of dollars

For the purposes of this basic environment, we only record the two rows that
are strictly necessary for the calculation, plus a few distractor rows so the
database looks a bit more realistic.
"""

def create_db(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow re-generation.
    cur.execute("DROP TABLE IF EXISTS mortgage_loans_summary")

    cur.execute(
        """
        CREATE TABLE mortgage_loans_summary (
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (metric, year)
        )
        """
    )

    # Insert the rows that are essential for the answer.
    essential_rows = [
        (
            "carrying amount reported on the consolidated balance sheet",
            2009,
            3338,
        ),
        (
            "carrying amount reported on the consolidated balance sheet",
            2008,
            4273,
        ),
    ]

    # Add a handful of distractor rows (optional but makes the DB look richer).
    distractor_rows = [
        ("aggregate fair value in excess of unpaid principal balance", 2009, 55),
        ("aggregate fair value in excess of unpaid principal balance", 2008, 138),
        (
            "balance of non-accrual loans or loans more than 90 days past due",
            2009,
            4,
        ),
        (
            "balance of non-accrual loans or loans more than 90 days past due",
            2008,
            9,
        ),
    ]

    cur.executemany(
        "INSERT INTO mortgage_loans_summary (metric, year, amount_millions) VALUES (?,?,?)",
        essential_rows + distractor_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()