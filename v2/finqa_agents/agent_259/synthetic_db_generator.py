import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a SQLite database modelling the small slice of data needed to
    answer the question. Only the columns strictly required for computing the
    percentage change in effective price per share are persisted. The schema
    can be extended later in the augmented version.
    """

    # Remove existing database if present to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    # For this simple version we only need the effective price per share for
    # two reporting dates.  We store them in a single table.
    cursor.execute(
        """
        CREATE TABLE effective_price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_label TEXT NOT NULL,      -- e.g. 'fiscal 2012 july 2012'
            period_date  TEXT NOT NULL,      -- ISO date representation of the end of the period (yyyy-mm-dd)
            effective_price REAL NOT NULL    -- Effective price per share (USD)
        )
        """
    )

    # ------------------------------------------------------------------
    # Data insertion – only the rows we need for the task
    # ------------------------------------------------------------------
    data = [
        ("fiscal 2012 december 2011", "2011-12-31", 101.75),
        ("fiscal 2012 july 2012", "2012-07-31", 125.50),
    ]

    cursor.executemany(
        """
        INSERT INTO effective_price_history (period_label, period_date, effective_price)
        VALUES (?, ?, ?)
        """,
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the Visa share-repurchase scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
