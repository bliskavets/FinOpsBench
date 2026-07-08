import argparse
import sqlite3
import os

"""
This generator builds a minimal SQLite database that stores the average price
paid per share for the companyʼs repurchases during Q4-2009.  
Only the information needed to answer the question is inserted so the task
remains focused on reasoning rather than data-gathering.
"""

def build_db(db_path: str):
    # Remove existing db to guarantee idempotency when the script is re-run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema --------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE share_repurchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period TEXT NOT NULL,
            average_price_paid REAL   -- can be NULL when not disclosed
        );
        """
    )

    # Populate table with the three months in question --------------------
    repurchase_rows = [
        ("october 1-31 2009", 24.54),
        ("november 1-30 2009", None),   # price not reported in filing
        ("december 1-31 2009", 32.03),
    ]

    cur.executemany(
        "INSERT INTO share_repurchases (period, average_price_paid) VALUES (?, ?);",
        repurchase_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
