import argparse
import sqlite3
from pathlib import Path
from datetime import datetime

"""
This script creates a minimal **synthetic_finance.db** SQLite database that
contains just enough information to answer the question:
"As of January 31 , 2009 what percentage of employees are members of
International Brotherhood of Electrical Workers?"

Schema
======
1. company_snapshot
   • company_id  INTEGER PRIMARY KEY
   • company_name TEXT
   • snapshot_date DATE (ISO-8601)
   • total_employees INTEGER

2. union_contracts
   • id INTEGER PRIMARY KEY
   • company_id INTEGER REFERENCES company_snapshot(company_id)
   • union_name TEXT
   • employees INTEGER  (number of employees represented by the union at the snapshot date)
   • contract_expires DATE (ISO-8601)

The tables are populated with the values extracted from the scenario:
– Company snapshot for ONEOK on 2009-01-31 with 4 742 employees.
– Three union rows, including the International Brotherhood of Electrical Workers (312 employees).

The database can later be expanded, but this is the minimal version required for step 2.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_snapshot (
            company_id INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL,
            snapshot_date DATE NOT NULL,
            total_employees INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS union_contracts (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            union_name TEXT NOT NULL,
            employees INTEGER NOT NULL,
            contract_expires DATE NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company_snapshot(company_id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert company snapshot (ONEOK as per scenario)
    cur.execute(
        """
        INSERT INTO company_snapshot (company_name, snapshot_date, total_employees)
        VALUES (?, ?, ?)
        """,
        (
            "ONEOK",
            "2009-01-31",
            4742,
        ),
    )
    company_id = cur.lastrowid

    # Insert union contract rows
    unions = [
        ("United Steelworkers of America", 414, "2009-06-30"),
        ("International Union of Operating Engineers", 13, "2009-06-30"),
        ("International Brotherhood of Electrical Workers", 312, "2010-06-30"),
    ]

    cur.executemany(
        """
        INSERT INTO union_contracts (company_id, union_name, employees, contract_expires)
        VALUES (?, ?, ?, ?)
        """,
        [(company_id, u[0], u[1], u[2]) for u in unions],
    )
    conn.commit()


def build_database(db_path: Path) -> None:
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument("--output", type=str, default="synthetic_finance.db", help="Path to output sqlite DB file.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
