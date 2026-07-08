import argparse
import sqlite3

"""
Synthetic Database Generator (basic version)
-------------------------------------------
This script builds a minimal SQLite database that contains exactly the
information required to answer the question:
    "What was the percentual increase in the additions during 2004 and 2005?"

Schema
======
Table: additions
    year   INTEGER  -- fiscal year corresponding to the line "additions during period ..."
    amount INTEGER  -- amount (in thousands of dollars)

Only the two rows that are strictly needed (2004 and 2005) are inserted in
this basic database.  The augmented generator will add more distracting data.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS additions (
            year   INTEGER PRIMARY KEY,
            amount INTEGER NOT NULL
        );
        """
    )

    # Insert the two necessary rows
    rows = [
        (2004, 82551),  # additions during period for 2004
        (2005, 83656),  # additions during period for 2005
    ]
    cur.executemany("INSERT OR REPLACE INTO additions (year, amount) VALUES (?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of the SQLite DB to generate")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
