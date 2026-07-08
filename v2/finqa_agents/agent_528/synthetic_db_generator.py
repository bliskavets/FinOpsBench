import argparse
import os
import sqlite3
from datetime import datetime


def create_database(db_path: str):
    """Create a SQLite database that models the Asset Retirement Obligation (ARO) balances
    and the yearly movements for the synthetic scenario.
    Only the tables necessary for answering the current question are created, but they
    already contain enough information for multi-hop retrieval (balances + movements).
    """

    # Remove an existing database so the generator is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Core table: year-end & opening balances of ARO (in millions)
    cur.execute(
        """
        CREATE TABLE aro_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            balance_date TEXT NOT NULL,   -- ISO formatted date string
            label TEXT NOT NULL,          -- e.g. 'balance at january 1 2009'
            balance_millions INTEGER NOT NULL
        )
        """
    )

    # Supplementary table showing the movements within each year (not strictly
    # required for the answer now but useful for later, more complex tasks).
    cur.execute(
        """
        CREATE TABLE aro_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movement_date TEXT NOT NULL,
            description TEXT NOT NULL,
            amount_millions INTEGER NOT NULL
        )
        """
    )

    # Insert the balances exactly as they appear in the markdown table of the scenario
    balances = [
        ("2009-01-01", "balance at january 1 2009", 3),
        ("2009-12-31", "balance at december 31 2009", 3),
        ("2010-12-31", "balance at december 31 2010", 20),
        ("2011-12-31", "balance at december 31 2011", 25),
    ]
    cur.executemany(
        "INSERT INTO aro_balances (balance_date, label, balance_millions) VALUES (?, ?, ?)",
        balances,
    )

    # Insert some movement rows – they do not influence the final answer directly
    # but make future reasoning paths more interesting.
    movements = [
        ("2010-05-01", "obligation relating to the future retirement of a facility", 17),
        ("2011-03-15", "obligation relating to the future retirement of a facility", 5),
        ("2009-06-30", "accretion expense", 0),
        ("2010-06-30", "accretion expense", 0),
        ("2011-06-30", "accretion expense", 0),
        ("2009-09-30", "payment of asset retirement obligation", 0),
        ("2010-09-30", "payment of asset retirement obligation", 0),
        ("2011-09-30", "payment of asset retirement obligation", 0),
    ]
    cur.executemany(
        "INSERT INTO aro_movements (movement_date, description, amount_millions) VALUES (?, ?, ?)",
        movements,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite DB for the ARO scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()