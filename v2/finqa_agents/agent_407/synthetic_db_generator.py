import argparse
import sqlite3
import os

def create_db(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists for idempotency
    cur.execute("DROP TABLE IF EXISTS benefit_payments")

    # Create the table
    cur.execute(
        """
        CREATE TABLE benefit_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL
        );
        """
    )

    # Insert the minimal data required to answer the question
    data = [
        ("qualified defined benefit pension plans", 2016, 2160),
        ("qualified defined benefit pension plans", 2017, 2240)
    ]
    cur.executemany(
        "INSERT INTO benefit_payments (plan, year, amount_millions) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database file to create.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()