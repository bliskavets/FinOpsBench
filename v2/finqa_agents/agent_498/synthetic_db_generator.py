import argparse
import sqlite3
import os

"""
This script creates a very small SQLite database that contains exactly the
information required to answer the sample financial-analysis question:
"What was the percent of the net sales from 2012 to 2013?"

Schema
------
Table: financials
    year                INTEGER  -- fiscal year (primary key)
    net_sales           REAL     -- net sales amount in millions USD
    operating_profit    REAL     -- (noise) not needed for the question
    operating_margins   TEXT     -- (noise) not needed for the question
    backlog             REAL     -- (noise) not needed for the question

Only three rows (2012-2014) are inserted.  Additional columns are included so
that the DB already contains some irrelevant data, forcing the later agent to
choose the correct column.
"""

def create_db(path: str):
    # Remove existing file if any (to allow repeated runs)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE financials (
            year INTEGER PRIMARY KEY,
            net_sales REAL NOT NULL,
            operating_profit REAL,
            operating_margins TEXT,
            backlog REAL
        );
        """
    )

    # Insert the known data from the scenario’s markdown table
    rows = [
        # year, net_sales, operating_profit, operating_margins, backlog
        (2012, 8846.0, 808.0, "9.1%", 8700.0),
        (2013, 8367.0, 759.0, "9.1%", 8300.0),
        (2014, 7788.0, 699.0, "9.0%", 8700.0),
    ]
    cur.executemany(
        "INSERT INTO financials VALUES (?, ?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite file path")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
