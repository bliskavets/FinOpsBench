import argparse
import sqlite3
import os

"""Synthetic Database Generator (Step 2)
Creates an SQLite database that models the information needed to answer the
question: "what percentage of the estimated purchase price is goodwill?"

The database captures a simplified representation of the purchase price
allocation the company disclosed.  Only the data points that are required to
compute the answer are included at this stage.

Schema
------
1. purchase_components
   - component TEXT PRIMARY KEY  -- name of the component (e.g., goodwill)
   - amount_thousands INTEGER    -- amount in thousands of dollars

2. purchase_overview
   - id INTEGER PRIMARY KEY
   - estimated_purchase_price_thousands INTEGER  -- total purchase price in thousands
"""

PURCHASE_COMPONENTS = [
    ("net tangible assets", 800),
    ("in_process_r_and_d", 10_200),
    ("developed_technology_and_know_how", 39_500),
    ("customer_relationship", 15_700),
    ("trade_name", 3_300),
    ("order_backlog", 800),
    ("deferred_income_taxes", 4_400),
    # The critical line for answering the question:
    ("goodwill", 145_900),
]

ESTIMATED_PURCHASE_PRICE = 220_600  # in thousands


def build_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop tables if they already exist to allow re-generation
        cur.execute("DROP TABLE IF EXISTS purchase_components")
        cur.execute("DROP TABLE IF EXISTS purchase_overview")

        # Create tables
        cur.execute(
            """
            CREATE TABLE purchase_components (
                component TEXT PRIMARY KEY,
                amount_thousands INTEGER NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE purchase_overview (
                id INTEGER PRIMARY KEY,
                estimated_purchase_price_thousands INTEGER NOT NULL
            )
            """
        )

        # Insert data
        cur.executemany(
            "INSERT INTO purchase_components (component, amount_thousands) VALUES (?, ?)",
            PURCHASE_COMPONENTS,
        )
        cur.execute(
            "INSERT INTO purchase_overview (id, estimated_purchase_price_thousands) VALUES (1, ?)",
            (ESTIMATED_PURCHASE_PRICE,),
        )

        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()