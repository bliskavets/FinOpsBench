import argparse
import sqlite3

"""
Synthetic Database Generator for Stock Compensation Scenario
This script builds a minimal SQLite database that contains the data
necessary to answer the question:
    "What was the change in the stock-compensation-plans RSU in millions from 2007 to 2008?"

Schema overview
---------------
Table: stock_compensation
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    year            INTEGER               -- calendar year
    category        TEXT                  -- e.g. 'rsus', 'performance plans', etc.
    amount_million  INTEGER               -- value in millions of dollars

Only a handful of rows are strictly required, but we also insert some
irrelevant rows (noise) to make the database a bit more realistic while
keeping it lightweight.
"""

def build_database(path: str):
    con = sqlite3.connect(path)
    cur = con.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_compensation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_million INTEGER NOT NULL
        );
        """
    )

    # Insert RSU data (critical for answering the question)
    rsu_rows = [
        (2007, "rsus", 109),
        (2008, "rsus", 132),
        (2009, "rsus", 124),
    ]

    # Insert additional, non-critical categories for the same years
    other_rows = [
        (2007, "performance plans", 54),
        (2008, "performance plans", 67),
        (2009, "performance plans", 60),
        (2007, "stock options", 22),
        (2008, "stock options", 24),
        (2009, "stock options", 21),
        (2007, "employee stock purchase plans", 3),
        (2008, "employee stock purchase plans", 3),
        (2009, "employee stock purchase plans", 4),
    ]

    cur.executemany(
        "INSERT INTO stock_compensation (year, category, amount_million) VALUES (?, ?, ?);",
        rsu_rows + other_rows,
    )

    con.commit()
    con.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()