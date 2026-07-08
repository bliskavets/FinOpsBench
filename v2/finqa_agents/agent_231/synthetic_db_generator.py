import argparse
import sqlite3
import os

"""
This script builds a very small SQLite database containing just enough structured
information to answer the question:
    "what was the percentage decrease in annual sales of printing papers and
     graphic arts supplies and equipment from 2008 to 2009?"

Table created
-------------
product_sales(
    id                INTEGER PRIMARY KEY,
    product_category   TEXT,          -- e.g. "printing papers and graphic arts supplies and equipment"
    year               INTEGER,       -- calendar year of the sales figure
    sales_billion_usd  REAL           -- sales number in billions of USD
)

Only three rows are inserted for the required product-category covering years
2007-2009.  (2007 is included simply to look realistic but is not strictly
needed by the current question.)
"""

def build_db(db_path: str):
    # Remove existing DB to make script idempotent in repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute("""
        CREATE TABLE product_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_category TEXT NOT NULL,
            year INTEGER NOT NULL,
            sales_billion_usd REAL NOT NULL
        );
    """)

    # Insert the three yearly sales figures mentioned in the scenario
    rows = [
        ("printing papers and graphic arts supplies and equipment", 2007, 4.7),
        ("printing papers and graphic arts supplies and equipment", 2008, 5.2),
        ("printing papers and graphic arts supplies and equipment", 2009, 4.1),
    ]
    cur.executemany(
        "INSERT INTO product_sales (product_category, year, sales_billion_usd) VALUES (?,?,?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB should be stored.",
    )
    args = parser.parse_args()

    build_db(args.output)

if __name__ == "__main__":
    main()