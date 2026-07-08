import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: str):
    """Create a small sqlite database modelling the issuer share-repurchase table
    needed to answer the question. Only the information that is strictly
    necessary for the initial (non-augmented) environment is stored.
    """

    # Ensure parent directory exists (helpful when paths contain sub-folders)
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Main table holding the core data we will need later.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_purchases (
            period TEXT PRIMARY KEY,
            total_shares INTEGER NOT NULL,          -- number of shares purchased in the period
            avg_price REAL NOT NULL                -- average price paid per share (USD)
        );
        """
    )

    # 2. Populate the table with the rows reproduced from the report.
    purchase_rows = [
        (
            "10/2/05 to 10/29/05",  # period
            5_506_400,               # total shares purchased
            21.16                    # average price paid per share (USD)
        ),
        (
            "10/30/05 to 11/26/05",
            4_968_768,
            22.59
        ),
        (
            "11/27/05 to 12/31/05",
            5_824_970,
            23.26
        )
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO equity_purchases (period, total_shares, avg_price)
        VALUES (?, ?, ?);
        """,
        purchase_rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written"
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()