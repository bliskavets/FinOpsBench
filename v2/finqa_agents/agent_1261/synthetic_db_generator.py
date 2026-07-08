import argparse
import sqlite3
import os

"""
Synthetic Database Generator (initial version)
---------------------------------------------
This script builds a very small SQLite database that contains exactly the
information required to compute the answer for the current task:

    ratio = allowance_for_loan_losses_prime_mortgage_and_option_arm /\
            net_aggregate_carrying_amount_pools

Two rows are stored in a single table `pool_financials`:
    1. allowance_for_loan_losses_prime_mortgage_and_option_arm -> 1.6 (billions)
    2. net_aggregate_carrying_amount_pools                   -> 47.2 (billions)

The database file is written to the path given via the `--output` argument
(default: `synthetic_finance.db`).
"""

def create_db(db_path: str):
    # Remove existing DB if present for idempotency during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Single minimal table that keeps metric name and its numeric value (in billions)
    cur.execute(
        """
        CREATE TABLE pool_financials (
            metric TEXT PRIMARY KEY,
            amount_billion REAL NOT NULL
        )
        """
    )

    # Insert the two values extracted from the scenario description
    data = [
        ("allowance_for_loan_losses_prime_mortgage_and_option_arm", 1.6),
        ("net_aggregate_carrying_amount_pools", 47.2),
    ]
    cur.executemany("INSERT INTO pool_financials (metric, amount_billion) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the generated SQLite database file.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
