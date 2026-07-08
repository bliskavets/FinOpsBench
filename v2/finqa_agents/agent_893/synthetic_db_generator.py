import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal SQLite database containing the information needed to answer
    the question: the balance of class-A common stock and class-B common stock
    at 31-Dec-2017.
    """
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow repeatable runs
    cur.execute("DROP TABLE IF EXISTS share_balances")

    # Simple schema: one row per year end, stores balances for both share classes
    cur.execute(
        """
        CREATE TABLE share_balances (
            year INTEGER PRIMARY KEY,
            class_a_balance INTEGER NOT NULL,
            class_b_balance INTEGER NOT NULL
        )
        """
    )

    # Insert the data we need (can add additional years for completeness)
    rows = [
        (2016, 2014, 2014),        # prior year – not directly needed but realistic
        (2017, 422208, 706985)     # year in question
    ]
    cur.executemany(
        "INSERT INTO share_balances (year, class_a_balance, class_b_balance) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for financial scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite db will be written.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()