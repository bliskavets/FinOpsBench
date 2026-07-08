import argparse
import sqlite3
import os


def create_db(path: str):
    # Remove existing DB to ensure idempotency
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Table to store restricted cash balances by date and category
    cur.execute(
        """
        CREATE TABLE restricted_cash_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date TEXT NOT NULL,          -- e.g., '2006-07-01'
            category TEXT NOT NULL,            -- e.g., 'funds_deposited_in_insurance_trusts'
            amount INTEGER NOT NULL            -- stored in cents (no decimals here, so dollars)
        );
        """
    )

    # Insert the minimal rows required for this task
    rows = [
        ("2006-07-01", "funds_deposited_in_insurance_trusts", 82_653_000),
        ("2006-07-01", "escrow_funds_related_to_acquisitions", 19_621_000),
        ("2006-07-01", "total", 102_274_000),
    ]
    cur.executemany(
        "INSERT INTO restricted_cash_balances (as_of_date, category, amount) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to output sqlite database file"
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
