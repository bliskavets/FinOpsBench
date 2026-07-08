import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a SQLite database containing stock repurchase information
    for October, November, and December (plus an aggregated total row).
    The data are sufficient to compute the price range requested in the task.
    """

    # Delete existing db if present to ensure a clean build each run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table to hold repurchase information
    cur.execute(
        """
        CREATE TABLE stock_repurchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period TEXT NOT NULL,
            total_shares_purchased INTEGER,
            avg_price_paid REAL,
            shares_public_program INTEGER,
            max_shares_remaining INTEGER
        );
        """
    )

    # Populate table with the synthetic data mirroring the scenario
    data = [
        ("october", 13, 60.05, None, 22552),
        ("november", 750, 55.08, 750, 21802),
        ("december", 292, 55.74, 251, 21551),
        ("total", 1055, 55.32, 1001, None),  # aggregated row, not used for the answer
    ]

    cur.executemany(
        """INSERT INTO stock_repurchases
            (period, total_shares_purchased, avg_price_paid, shares_public_program, max_shares_remaining)
            VALUES (?, ?, ?, ?, ?);
        """,
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the stock price range task.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )

    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
