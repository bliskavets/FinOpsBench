import argparse
import sqlite3
import os

"""
Synthetic Database Generator (Step 2)
------------------------------------
This script creates the *minimal* SQLite database that contains just enough
information to answer the question:

"Of the total AUS net inflows/(outflows) for 2014 were fixed-income asset
inflows in connection with our acquisition of Deutsche Asset & Wealth
Management’s stable value business greater than the liquidity-products inflows
in connection with our acquisition of RBS Asset Management’s money-market
funds?"

Schema (minimal version)
------------------------
Table: aus_net_inflows_2014
    id               INTEGER PRIMARY KEY
    asset_class      TEXT              -- e.g. "fixed income", "liquidity products"
    amount_billion   REAL              -- positive number, in billions USD
    acquisition_desc TEXT              -- free-text description of the acquisition context

Only the two necessary rows are inserted:
    1. Fixed income  : 19  (Deutsche AWM stable value business)
    2. Liquidity prod: 6   (RBS AM money-market funds)

The database file is written to the path supplied via the --output argument
(default: synthetic_finance.db).
"""

def create_db(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Drop table if it already exists for idempotency
        cur.execute("DROP TABLE IF EXISTS aus_net_inflows_2014;")

        # Create table
        cur.execute(
            """
            CREATE TABLE aus_net_inflows_2014 (
                id INTEGER PRIMARY KEY,
                asset_class TEXT NOT NULL,
                amount_billion REAL NOT NULL,
                acquisition_desc TEXT
            );
            """
        )

        # Insert the two relevant rows
        rows = [
            (
                1,
                "fixed income",
                19.0,
                "Inflows linked to acquisition of Deutsche Asset & Wealth Management stable value business",
            ),
            (
                2,
                "liquidity products",
                6.0,
                "Inflows linked to acquisition of RBS Asset Management money-market funds",
            ),
        ]
        cur.executemany(
            "INSERT INTO aus_net_inflows_2014 (id, asset_class, amount_billion, acquisition_desc) VALUES (?, ?, ?, ?);",
            rows,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Synthetic finance DB created at {args.output}")


if __name__ == "__main__":
    main()