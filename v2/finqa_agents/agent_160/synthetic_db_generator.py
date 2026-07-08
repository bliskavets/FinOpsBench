import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator for the financial scenario.

This script builds a very small SQLite database that holds exactly the data
points necessary to answer the question:
"What percent of the net change in revenue between 2006 and 2007 was due to
fuel recovery?"

The DB schema consists of two tables:
1. net_revenue_yearly(year INTEGER PRIMARY KEY, amount REAL)
2. variance_components(id INTEGER PRIMARY KEY AUTOINCREMENT, description TEXT, amount REAL)

Only the rows that are strictly required for the computation are inserted.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they exist to allow re-generation without errors.
    cur.executescript(
        """
        DROP TABLE IF EXISTS net_revenue_yearly;
        DROP TABLE IF EXISTS variance_components;
        """
    )

    # Create the tables.
    cur.executescript(
        """
        CREATE TABLE net_revenue_yearly (
            year INTEGER PRIMARY KEY,
            amount REAL NOT NULL
        );

        CREATE TABLE variance_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )

    # Insert the yearly net revenue values (in millions of dollars).
    yearly_data = [
        (2006, 192.2),
        (2007, 231.0),
    ]
    cur.executemany(
        "INSERT INTO net_revenue_yearly(year, amount) VALUES (?, ?);",
        yearly_data,
    )

    # Insert the relevant variance component we care about for the question.
    variance_rows = [
        ("fuel recovery", 42.6),
        # We omit the other rows (volume/weather, etc.) because they are not required
        # for computing the requested percentage. They will be reintroduced in the
        # augmented version of the database to increase complexity.
    ]
    cur.executemany(
        "INSERT INTO variance_components(description, amount) VALUES (?, ?);",
        variance_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create")
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)


if __name__ == "__main__":
    main()
