import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script creates a **synthetic** SQLite database that models a limited set of
financial statement data required to answer the question:
    "What was the percentage change in the consolidated net cash flows used for
     investing activities from 2009 to 2010?"

Only the data that can be useful for computing the answer is inserted.  A few
extra rows (un-related to the final answer) are also included to prevent trivial
solutions and to mimic a more realistic financial statement.

Schema
======
Table: cash_flow_statement
    year            INTEGER  -- Fiscal year (e.g. 2010)
    activity_type   TEXT     -- investing / financing / operating
    cash_flow_type  TEXT     -- descriptive label (e.g. "net cash flows used")
    amount_billion  REAL     -- Cash-flow amount expressed in billions USD.  A
                               negative number represents an outflow ("used"),
                               a positive number represents an inflow ("from").
PRIMARY KEY (year, activity_type)
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow_statement (
            year            INTEGER NOT NULL,
            activity_type   TEXT    NOT NULL,
            cash_flow_type  TEXT    NOT NULL,
            amount_billion  REAL    NOT NULL,
            PRIMARY KEY (year, activity_type)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core rows required for the answer
    core_rows = [
        (2010, "investing", "net cash flows used",  -4.2),  # outflow
        (2009, "investing", "net cash flows used",  -3.2),
    ]

    # Some additional, irrelevant rows to make the DB less trivial
    extra_rows = [
        (2011, "investing", "net cash flows used",  -5.1),
        (2008, "investing", "net cash flows used",  -3.8),
        (2010, "financing", "net cash flows from",   0.732),
        (2009, "financing", "net cash flows used",   -0.321),
        (2010, "operating", "net cash flows from",    4.9),
        (2009, "operating", "net cash flows from",    4.4),
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO cash_flow_statement
            (year, activity_type, cash_flow_type, amount_billion)
        VALUES (?, ?, ?, ?);
        """,
        core_rows + extra_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))

    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
