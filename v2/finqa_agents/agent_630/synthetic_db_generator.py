import argparse
import sqlite3

"""
This script generates a minimal SQLite database that contains exactly the
information required to answer the question:
    "What was the percentage increase in the statutory capital and surplus
     due to discount of certain A&E liabilities from 2008 to 2009?"

The only data we need are the discount amounts (in millions of USD) for the
years 2007–2009.  They are stored in the table `ae_liability_discount`.

Table: ae_liability_discount
------------------------------------------------------------
| year (INTEGER, PK) | discount_increase_musd (REAL)       |
------------------------------------------------------------

Rows inserted:
    2007 -> 140
    2008 -> 211
    2009 -> 215
"""

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ae_liability_discount (
            year INTEGER PRIMARY KEY,
            discount_increase_musd REAL NOT NULL
        );
        """
    )

    # Insert the required rows (idempotently — overwrite if already there)
    data = [
        (2007, 140.0),
        (2008, 211.0),
        (2009, 215.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO ae_liability_discount (year, discount_increase_musd) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
