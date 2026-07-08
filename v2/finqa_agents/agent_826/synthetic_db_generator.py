import argparse
import sqlite3
import os


def create_db(db_path: str):
    # Remove existing db if exists to guarantee fresh generation
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # The table models the activity in the accrual for fraud losses, fines and other charges
    cur.execute(
        """
        CREATE TABLE fraud_accrual_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL -- can be positive or negative depending on activity line
        );
        """
    )

    # Insert the lines exactly as they appear in the disclosure
    # 1. Beginning balance (May 31, 2012)
    cur.execute(
        "INSERT INTO fraud_accrual_activity (description, amount) VALUES (?, ?);",
        ("balance at may 31 2012", 67436)
    )

    # 2. Adjustments that reduced the accrual
    cur.execute(
        "INSERT INTO fraud_accrual_activity (description, amount) VALUES (?, ?);",
        ("adjustments", -31781)
    )

    # 3. Sub-total after adjustments
    cur.execute(
        "INSERT INTO fraud_accrual_activity (description, amount) VALUES (?, ?);",
        ("subtotal", 35655)
    )

    # 4. Payments made
    cur.execute(
        "INSERT INTO fraud_accrual_activity (description, amount) VALUES (?, ?);",
        ("payments", -35655)
    )

    # 5. Ending balance (May 31, 2013)
    cur.execute(
        "INSERT INTO fraud_accrual_activity (description, amount) VALUES (?, ?);",
        ("balance at may 31 2013", 2014)
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for fraud accrual activity.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to sqlite database file to create.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
