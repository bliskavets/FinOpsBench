import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains exactly the
information required to answer the question:
"What was the total interest expense incurred associated with the long term
subordinated notes from 2014 to 2016 (in thousands of dollars)?"

Schema (minimal version):
    Table: interest_expenses
        id                INTEGER PRIMARY KEY AUTOINCREMENT
        year              INTEGER           -- calendar year of expense
        note_type         TEXT              -- e.g., 'long-term subordinated'
        expense_thousands INTEGER           -- amount in thousands of dollars

Only the three rows that are strictly necessary are inserted in this minimal
version – one for each year 2014–2016.
"""


def build_db(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            note_type TEXT NOT NULL,
            expense_thousands INTEGER NOT NULL
        );
        """
    )

    # Clean slate in case we are regenerating
    cur.execute("DELETE FROM interest_expenses;")

    # Insert the three required rows (data derived from scenario table)
    data = [
        (2014, "long-term subordinated", 15749),
        (2015, "long-term subordinated", 15749),
        (2016, "long-term subordinated", 15749),
    ]
    cur.executemany(
        "INSERT INTO interest_expenses (year, note_type, expense_thousands) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for interest expense question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    build_db(args.output)
