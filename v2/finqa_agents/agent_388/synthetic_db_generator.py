import argparse
import sqlite3

"""
Synthetic database generator for the "uncertain tax positions" scenario.
This generator creates a minimal SQLite database that contains all the
information needed to compute the 2015 percentage change in uncertain tax
positions.  

Schema
------
Table: uncertain_tax_positions
    year                      INTEGER PRIMARY KEY
    balance_at_january_1      REAL    -- in millions USD
    balance_at_december_31    REAL    -- in millions USD

The script populates the table with data for three years (2013-2015).  
Only the 2015 record is strictly required for the task, but adding a few
extra rows makes the database look more realistic without affecting the
solution path.
"""

def build_database(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists so that the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS uncertain_tax_positions")

    cur.execute(
        """
        CREATE TABLE uncertain_tax_positions (
            year INTEGER PRIMARY KEY,
            balance_at_january_1 REAL,
            balance_at_december_31 REAL
        );
        """
    )

    # Populate with synthetic but scenario-consistent data (values in millions).
    data = [
        (2013, 141.0, 154.0),  # fabricated but plausible
        (2014, 164.0, 191.0),  # matches scenario table for 2014
        (2015, 191.0, 218.0),  # matches scenario table for 2015
    ]

    cur.executemany(
        "INSERT INTO uncertain_tax_positions VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for uncertain tax positions scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()