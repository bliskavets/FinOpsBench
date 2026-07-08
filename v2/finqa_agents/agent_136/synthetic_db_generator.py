import argparse
import os
import sqlite3

"""
synthetic_db_generator.py
------------------------
Creates a lightweight SQLite database that contains just enough synthetic data
needed to answer the question about the tax rate that applies to the gross
cumulative-effect adjustment recognised after adoption of the
other-than-temporary-impairment guidance.

Schema (v1 – minimal):
    adjustments
        id              INTEGER PRIMARY KEY
        description     TEXT            -- e.g. 'gross', 'tax', 'net'
        amount          REAL            -- numeric amount (signed where
                                         parentheses in the report are
                                         captured as negative numbers)
        currency        TEXT            -- keep for realism, always 'USD'
        notes           TEXT            -- optional free-text

Only three rows are required to solve the task, but having the dedicated table
makes it possible to add more distractions in the augmented version.
"""

def create_connection(db_path: str) -> sqlite3.Connection:
    """Opens a SQLite connection, removing the file first if it already exists."""
    # Ensure we are starting from a clean state every time the generator runs
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Creates the minimal table(s) we need."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE adjustments (
            id INTEGER PRIMARY KEY,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT DEFAULT 'USD',
            notes TEXT
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows required for the problem."""
    data = [
        # description, amount, notes
        (
            "gross",  # cumulative-effect adjustment gross
            65658.0,
            "Gross cumulative-effect adjustment recognised on adoption"
        ),
        (
            "tax",  # tax effect; negative because parentheses = outflow
            -8346.0,
            "Tax impact related to the gross adjustment"
        ),
        (
            "net",  # net figure shown for completeness (not actually used)
            57312.0,
            "Net cumulative-effect adjustment after tax"
        ),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO adjustments (description, amount, notes) VALUES (?, ?, ?)",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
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
