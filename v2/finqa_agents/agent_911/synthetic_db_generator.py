import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
Creates a lightweight SQLite database that stores the information required to
answer the question "by what percent did the balance of deferred tax assets
increase between 2016 and 2018?".

Schema (minimal version)
========================
valuation_allowances (
    year INTEGER,             -- Fiscal year
    metric TEXT,              -- Description of metric (e.g., 'balance_end')
    amount REAL               -- Dollar amount in millions
)

Only the rows that are strictly necessary for solving the task are inserted,
namely the balance at end of fiscal year for 2016, 2017 and 2018.  Other rows
can be added later in the augmented version to increase complexity.
"""

def create_database(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotency for repeated runs)
    cur.execute("DROP TABLE IF EXISTS valuation_allowances")

    # Create the table
    cur.execute(
        """
        CREATE TABLE valuation_allowances (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, metric)
        )
        """
    )

    # Insert required data (amounts are in millions, taken from scenario table)
    data = [
        (2018, "balance_end", 229.4),
        (2017, "balance_end", 219.1),
        (2016, "balance_end", 177.2),
    ]
    cur.executemany("INSERT INTO valuation_allowances (year, metric, amount) VALUES (?, ?, ?)", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored."
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
