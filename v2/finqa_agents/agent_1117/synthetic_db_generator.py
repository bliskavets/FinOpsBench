import argparse
import sqlite3

"""
Synthetic DB Generator (basic version)
--------------------------------------
This script creates the minimum set of tables and rows required to
answer the question:
    "what is the annual interest expense related to the 7.125% notes, in millions?"

Definition of interest expense required:
    interest_expense = principal (in millions) * interest_rate (as decimal)

To enable that calculation we store the following information for each
note issue:
    • name              – descriptive text for the note issue
    • rate_percent      – nominal coupon rate in percent (e.g. 7.125 for 7.125%)
    • principal_million – principal amount outstanding, already expressed
                           in millions of USD (e.g. 500.0 for $500 million)
    • year              – the balance‐sheet year the data relates to

Only a single table is strictly necessary, called `notes`, holding the
columns above.  A single row for the 7.125 % notes (year 2005) is
inserted so that the tools—as well as the human written plan—can derive
both the rate and the principal and compute the interest expense.
"""

def create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            rate_percent REAL NOT NULL,
            principal_million REAL NOT NULL,
            year INTEGER NOT NULL
        );
        """
    )


def seed_data(cur: sqlite3.Cursor):
    # Insert the single row required for the basic environment
    cur.execute(
        """
        INSERT INTO notes (name, rate_percent, principal_million, year)
        VALUES (?, ?, ?, ?)
        """,
        ("7.125% notes", 7.125, 500.0, 2005),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_schema(cur)
    seed_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()