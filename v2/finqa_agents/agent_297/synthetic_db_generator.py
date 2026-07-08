import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains the exact
information needed to answer the question:
"2012 debt maturities is what percent higher than the next highest year (2011)?"

The relevant data are the long-term debt maturities (amounts shown in thousands)
for the years 2009–2013.  They are inserted into a single table called
`debt_maturities`.

Schema:
    debt_maturities(
        year INTEGER PRIMARY KEY,   -- calendar year
        amount_thousands INTEGER    -- amount (already in thousands of dollars)
    )
"""

def create_database(db_path: str):
    # Remove any existing database so that repeated runs yield the same result
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE debt_maturities (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    # Insert synthetic rows (values taken from the scenario’s table)
    data = [
        (2009, 516_019),
        (2010, 763_036),
        (2011, 897_367),
        (2012, 3_625_459),
        (2013, 579_461),
    ]
    cur.executemany("INSERT INTO debt_maturities (year, amount_thousands) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
