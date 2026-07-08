import argparse
import sqlite3

"""
Synthetic DB Generator (basic version)
-------------------------------------
Creates an SQLite database with just enough structured data to be able to
answer the question:

    "A hypothetical 100-basis-point increase in interest rates along the entire
    curve for 2011 and 2010 would increase our annual interest cost by what
    average amount, in millions?"

Schema
======
interest_rate_sensitivity
-----------------------------------------------
| year INTEGER  | bp_shift INTEGER  | cost_increase_mil REAL |
-------------------------------------------------------------
Each row stores (Year, size of parallel shift in basis points, resulting
increase in annual interest cost in millions of dollars).
Only the two rows actually needed for the question are inserted.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_rate_sensitivity (
            year INTEGER NOT NULL,
            bp_shift INTEGER NOT NULL,
            cost_increase_mil REAL NOT NULL,
            PRIMARY KEY (year, bp_shift)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the two key sensitivity numbers for 2011 and 2010."""
    data = [
        (2011, 100, 12.3),  # $12.3 million
        (2010, 100, 11.0),  # $11.0 million
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO interest_rate_sensitivity (year, bp_shift, cost_increase_mil) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Create synthetic finance DB for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()

    # Build the DB
    conn = sqlite3.connect(args.output)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()
