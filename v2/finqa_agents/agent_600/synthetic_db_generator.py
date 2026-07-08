import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script creates a tiny SQLite database that reflects the portion of the
# Synopsys purchase-price-allocation table that is necessary to answer the
# question.  It purposefully contains only the data points that will be needed
# by the tools (added in the next step).
# -----------------------------------------------------------------------------

DATA = [
    # (item_name, amount_in_thousands)
    ("cash_paid", 373_519),
    ("fair_value_of_shares_to_be_acquired_through_follow_on_merger", 34_054),
    ("fair_value_of_equity_awards_allocated_to_purchase_consideration", 9_383),
    ("total_purchase_consideration", 416_956),
    ("goodwill", 247_482),
    ("identifiable_intangibles_assets_acquired", 108_867),
    ("cash_and_other_assets_acquired", 137_222),
    ("liabilities_assumed", -76_615),
]

def create_db(db_path: str):
    # Remove old database if it exists so that repeated runs are idempotent.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A very small schema: one table that maps the line-item names from the
    # purchase allocation table to their numeric amounts (in thousands of USD).
    cur.execute(
        """
        CREATE TABLE purchase_allocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL UNIQUE,
            amount INTEGER NOT NULL  -- stored exactly as it appears in the filing (in thousands)
        );
        """
    )

    # Insert the synthetic rows.
    cur.executemany(
        "INSERT INTO purchase_allocations (item, amount) VALUES (?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Create synthetic finance DB for the QA task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)

    # Print a tiny success message so the caller knows something has happened.
    print(f"Synthetic DB created at {args.output}")


if __name__ == "__main__":
    main()