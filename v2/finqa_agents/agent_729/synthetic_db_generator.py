import argparse
import sqlite3

# -------------------------------------------------------------
# Synthetic Database Generator for the "allowance balance" task
# -------------------------------------------------------------
# This script creates a minimal SQLite database that contains
# just enough information to answer the question:
#     "What is the percentage change in the balance of allowances
#      from 2009 to 2010?"
#
# Schema (simplified):
#     allowance_balances
#         year               INTEGER  PRIMARY KEY
#         balance_dec31_usd  INTEGER  -- balance as of December 31 in USD (thousands)
#
# Data (sourced from the scenario):
#        year    balance_dec31_usd
#        -----   -----------------
#        2008    11482
#        2009    28520
#        2010    22505
#
# A more elaborate schema will be introduced in the augmented
# generator later.
# -------------------------------------------------------------

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Drop the table if it already exists (idempotency).
    cur.execute("DROP TABLE IF EXISTS allowance_balances;")

    # 2. Create the table.
    cur.execute(
        """
        CREATE TABLE allowance_balances (
            year               INTEGER PRIMARY KEY,
            balance_dec31_usd  INTEGER
        );
        """
    )

    # 3. Insert the required rows.
    rows = [
        (2008, 11482),
        (2009, 28520),
        (2010, 22505),
    ]
    cur.executemany("INSERT INTO allowance_balances (year, balance_dec31_usd) VALUES (?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the allowance balance question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Synthetic finance database successfully written to {args.output}")


if __name__ == "__main__":
    main()
