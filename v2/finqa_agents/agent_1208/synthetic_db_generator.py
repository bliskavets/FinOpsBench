import argparse
import sqlite3
from pathlib import Path

"""Synthetic DB generator for the financial disclosure snippet.

The minimal information required to answer the target question is:
1. Net sales attributed to the Men product category in 2006 (in thousands).
2. Total net revenues for 2006 (in thousands).

We model this with two tables:
    product_sales(category TEXT, year INTEGER, net_sales_thousands INTEGER)
    revenue_totals(year INTEGER, total_net_revenues_thousands INTEGER)

Additional rows (e.g. for 2005 or other categories) are inserted to make the
database look more realistic, but they are not strictly necessary for the
computation.
"""

PRODUCT_SALES_ROWS = [
    # year, category, net_sales_thousands
    (2006, "Men", 255_681),
    (2006, "Women", 85_695),
    (2006, "Youth", 31_845),
    (2006, "Apparel", 373_221),
    (2006, "Footwear", 26_874),
    (2006, "Accessories", 14_897),
    # Prior-year comparatives (noise rows that are irrelevant to the answer)
    (2005, "Men", 189_596),
    (2005, "Women", 53_500),
    (2005, "Youth", 18_784),
    (2005, "Apparel", 261_880),
]

REVENUE_TOTALS_ROWS = [
    # year, total_net_revenues_thousands
    (2006, 430_689),
    (2005, 281_053),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS product_sales (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            net_sales_thousands INTEGER NOT NULL,
            PRIMARY KEY (year, category)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_totals (
            year INTEGER PRIMARY KEY,
            total_net_revenues_thousands INTEGER NOT NULL
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO product_sales (year, category, net_sales_thousands) VALUES (?, ?, ?)",
        PRODUCT_SALES_ROWS,
    )
    cur.executemany(
        "INSERT OR REPLACE INTO revenue_totals (year, total_net_revenues_thousands) VALUES (?, ?)",
        REVENUE_TOTALS_ROWS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()