import argparse
import sqlite3

"""
This script creates a very small SQLite database that is *just sufficient* to answer
our current question: "considering the years 2013-2015 , what is the highest value of
interest incurred?"  

A single table `interest_financing` is created with the following columns:
    year                INTEGER PRIMARY KEY
    interest_incurred   REAL     -- value in millions USD
    capitalized_interest REAL    -- value in millions USD (not strictly needed for the
                                   current question, but keeps the schema aligned with
                                   the source table)
    interest_expense    REAL
The database is saved at the location provided by the --output argument (defaults to
"synthetic_finance.db" elsewhere in the pipeline).
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create table from scratch for idempotency.
    cur.execute("DROP TABLE IF EXISTS interest_financing")
    cur.execute(
        """
        CREATE TABLE interest_financing (
            year INTEGER PRIMARY KEY,
            interest_incurred REAL,
            capitalized_interest REAL,
            interest_expense REAL
        )
        """
    )

    # Insert the three rows extracted from the scenario table
    data = [
        (2015, 152.6, 49.1, 103.5),
        (2014, 158.1, 33.0, 125.1),
        (2013, 167.6, 25.8, 141.8),
    ]
    cur.executemany(
        "INSERT INTO interest_financing (year, interest_incurred, capitalized_interest, interest_expense) VALUES (?, ?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for interest figures (2013-2015).")
    parser.add_argument("--output", required=True, help="Path where the SQLite DB should be saved, e.g. synthetic_finance.db")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()