import argparse
import sqlite3

"""
synthetic_db_generator.py

Creates a minimal SQLite database required to answer the question:
"Based on average sales price, how much refined product sales revenue did MRO achieve in 2008?"

The revenue is computed as:
    revenue = total_refined_products_volume_2008 (in thousand barrels per day)
              * average_sales_price_2008 (in $/barrel)

To enable a multi-step reasoning path later on, we store the two inputs
(total volume and price) in separate tables.
"""


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table with daily volumes for each product group (thousand barrels per day)
    cur.execute(
        """
        CREATE TABLE refined_product_sales (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            product_group   TEXT NOT NULL,
            year            INTEGER NOT NULL,
            volume_kbd      INTEGER NOT NULL   -- thousand barrels per day
        );
        """
    )

    # Table with average sales price per barrel by year (USD)
    cur.execute(
        """
        CREATE TABLE average_sales_price (
            year                INTEGER PRIMARY KEY,
            price_per_barrel    REAL NOT NULL   -- dollars / barrel
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data derived directly from the scenario table
    volume_rows = [
        ("Gasoline", 2008, 756),
        ("Distillates", 2008, 375),
        ("Propane", 2008, 22),
        ("Feedstocks and special products", 2008, 100),
        ("Heavy fuel oil", 2008, 23),
        ("Asphalt", 2008, 76),
        ("Total", 2008, 1352),  # total in thousand barrels per day

        ("Total", 2007, 1410),  # extra years – distractors / realism
        ("Total", 2006, 1425),
    ]

    cur.executemany(
        "INSERT INTO refined_product_sales (product_group, year, volume_kbd) VALUES (?,?,?);",
        volume_rows,
    )

    price_rows = [
        (2008, 109.49),
        (2007, 86.53),
        (2006, 77.76),
    ]

    cur.executemany(
        "INSERT INTO average_sales_price (year, price_per_barrel) VALUES (?,?);",
        price_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
