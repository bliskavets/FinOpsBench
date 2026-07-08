import argparse
import sqlite3
from datetime import date

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists so that repeated runs start clean
    cur.execute("DROP TABLE IF EXISTS share_repurchases")

    # Table capturing the company share repurchase activity by calendar period
    cur.execute(
        """
        CREATE TABLE share_repurchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_start DATE NOT NULL,
            period_end   DATE NOT NULL,
            shares_purchased INTEGER NOT NULL,
            average_price_per_share REAL NOT NULL,
            shares_purchased_program INTEGER NOT NULL,
            amount_available_millions REAL NOT NULL
        )
        """
    )

    # Insert the three rows that appear in the disclosure
    rows = [
        # (period_start, period_end, shares, avg_price, shares_prog, amount_available)
        ("2012-10-01", "2012-10-28", 842_445, 93.38, 842_445, 2522),
        ("2012-10-29", "2012-11-25", 872_973, 90.86, 872_973, 2443),
        ("2012-11-26", "2012-12-31", 1_395_288, 92.02, 1_395_288, 2315),
    ]

    cur.executemany(
        """
        INSERT INTO share_repurchases (
            period_start, period_end, shares_purchased, average_price_per_share,
            shares_purchased_program, amount_available_millions)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
