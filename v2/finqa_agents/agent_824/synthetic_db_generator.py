import argparse
import sqlite3
import os

"""
Synthetic Database Generator (initial version)
---------------------------------------------
This script creates a minimal SQLite database that contains only the
information required to answer the question:
    "What is the growth rate in the number of employees from 1999 to 2000?"

Schema (initial version)
========================
Table: company_metrics
    year                INTEGER PRIMARY KEY
    num_employees       INTEGER              -- Head-count at year end
    -- Other business metrics can be added later when the environment is
    -- augmented (e.g. operating_expenses, revenue, etc.)

For now we only populate the rows we need (1999, 2000, 2001) so that the
agent can, in later steps, compute the growth rate between any two
consecutive years. The 2001 row is inserted to make the table look more
realistic and leave room for potential “distractor” information in the
augmented stage.

Values are taken directly from the scenario description/table provided in
the task statement.
"""

def create_connection(db_path: str):
    """Create a SQLite connection (overwrite DB if it already exists)."""
    # Ensure we start from a clean database each time.
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE company_metrics (
            year INTEGER PRIMARY KEY,
            num_employees INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the rows needed for the task."""
    data = [
        (1999, 17213),  # Taken from the scenario table
        (2000, 17604),  # Taken from the scenario table
        (2001, 19753),  # Extra year to make the DB look realistic
    ]
    conn.executemany(
        "INSERT INTO company_metrics (year, num_employees) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
