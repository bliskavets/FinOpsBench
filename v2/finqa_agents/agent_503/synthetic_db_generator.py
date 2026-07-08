import argparse
import sqlite3

"""
synthetic_db_generator.py

This script builds a minimal SQLite database that contains the pieces of
information necessary to answer the question:
    "What percent of the total amount is made up of non-cancelable operating leases?"

The schema is intentionally simple for the first version of the environment.
It contains a single table, `contractual_obligations`, with the overall totals
(from the table embedded in the scenario):

    category TEXT PRIMARY KEY
    total    REAL   -- amounts in millions of dollars

Rows inserted
-------------
1. noncancelable_operating_leases : 185
2. other_purchase_commitments     : 160
3. total_contractual_obligations  : 345

Having an explicit `total_contractual_obligations` row makes the percentage
calculation straightforward while keeping the environment small.
"""

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists so that re-running the script starts fresh.
    cur.execute("DROP TABLE IF EXISTS contractual_obligations")

    # Create schema.
    cur.execute(
        """
        CREATE TABLE contractual_obligations (
            category TEXT PRIMARY KEY,
            total    REAL
        )
        """
    )

    # Insert the synthetic data.
    data = [
        ("noncancelable_operating_leases", 185.0),
        ("other_purchase_commitments", 160.0),
        ("total_contractual_obligations", 345.0),
    ]
    cur.executemany(
        "INSERT INTO contractual_obligations (category, total) VALUES (?, ?)", data
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB with contractual obligations."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()