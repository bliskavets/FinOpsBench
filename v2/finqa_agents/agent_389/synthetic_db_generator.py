import sqlite3
import argparse

"""
synthetic_db_generator.py
------------------------
This script builds a synthetic SQLite database that contains the minimal amount of
information required to answer the question:
    "What was the percentage change in the general and administrative expenses in 2012?"

Schema
------
Table: general_admin_expenses
    year INTEGER PRIMARY KEY  -- fiscal year
    expense_million REAL      -- General & Administrative (G&A) expenses in millions of USD

Two rows are inserted corresponding to 2011 and 2012, the only years needed to
compute the percentage change from 2011 to 2012.

The database file is written to the path supplied via the --output argument
(default: "synthetic_finance.db").
"""

def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow re-generation.
    cur.execute("DROP TABLE IF EXISTS general_admin_expenses;")

    # Create the table.
    cur.execute(
        """
        CREATE TABLE general_admin_expenses (
            year INTEGER PRIMARY KEY,
            expense_million REAL
        );
        """
    )

    # Insert the synthetic data required for the question.
    data = [
        (2011, 43.1),  # $43.1 million in 2011
        (2012, 46.4),  # $46.4 million in 2012
    ]
    cur.executemany("INSERT INTO general_admin_expenses (year, expense_million) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database file.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()