import argparse
import sqlite3

"""
This script builds a *minimal* sqlite database that contains exactly the
pieces of structured information needed to compute the answer to the
question:
    "What was the average of non-interest income in 2008 and 2009, in billions?"

Schema (non-augmented version):
    Table: noninterest_income
        year            INTEGER PRIMARY KEY
        income_billion  REAL            -- value expressed in billions

Only the two required rows are inserted.  Extra distracting data will be
added later in the augmented generator.
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS noninterest_income (
            year INTEGER PRIMARY KEY,
            income_billion REAL NOT NULL
        );
        """
    )

    # Insert the two years we actually need
    cur.executemany(
        "INSERT OR REPLACE INTO noninterest_income (year, income_billion) VALUES (?, ?);",
        [
            (2008, 2.4),
            (2009, 7.1),
        ],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB with minimal schema.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database file to create.")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
