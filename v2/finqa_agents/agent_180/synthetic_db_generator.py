#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a **minimal** SQLite database that contains just enough information
for an external agent to compute the answer to the question:
    "What is the average assets (in billions) for each of the firm's self-sponsored conduits?"

Schema
------
1.  Conduits
        id                INTEGER PRIMARY KEY
        name              TEXT            – conduit identifier
        is_self_sponsored BOOLEAN         – 1 if the conduit is self-sponsored by the firm

2.  FinancialStatements
        id        INTEGER PRIMARY KEY
        metric    TEXT    – name of the metric (e.g. "assets")
        reported  REAL    – reported value (in billions)
        pro_forma REAL    – pro-forma value (in billions)
        year      INTEGER – fiscal year

Initial Data
------------
•   Four rows in Conduits are inserted representing the firm’s four self-sponsored
    multi-seller conduits.
•   One row is inserted into FinancialStatements containing the reported and
    pro-forma total assets from the table in the scenario (year 2007).

The generated database is written to the path supplied via the ``--output`` CLI
parameter (defaults to ``synthetic_finance.db``).
"""
import argparse
import sqlite3
from pathlib import Path

def build_database(db_path: Path):
    # Connect (will create file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS Conduits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            is_self_sponsored BOOLEAN NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS FinancialStatements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            reported REAL NOT NULL,
            pro_forma REAL NOT NULL,
            year INTEGER NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Populate minimal required data
    # ------------------------------------------------------------------
    # Insert four self-sponsored conduits (names are arbitrary)
    conduits = [
        ("Alpha Multi-Seller", 1),
        ("Bravo Multi-Seller", 1),
        ("Charlie Multi-Seller", 1),
        ("Delta Multi-Seller", 1),
    ]
    cur.executemany("INSERT INTO Conduits (name, is_self_sponsored) VALUES (?, ?);", conduits)

    # Insert the reported assets row (values in billions, year 2007)
    cur.execute(
        """
        INSERT INTO FinancialStatements (metric, reported, pro_forma, year)
        VALUES (?, ?, ?, ?);
        """,
        ("assets", 1562.1, 1623.9, 2007),
    )

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure the folder exists
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()