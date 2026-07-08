import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Creates a tiny synthetic finance database sufficient to answer the question.

    Schema:
        consolidated_assets(
            asset_type TEXT,
            fiscal_year INTEGER,
            amount REAL  -- stored in billions of dollars
        )
    """

    # Remove existing DB for idempotency when re-running the generator
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Core table for this simple environment
    cur.execute(
        """
        CREATE TABLE consolidated_assets (
            asset_type   TEXT NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            amount       REAL NOT NULL,
            PRIMARY KEY (asset_type, fiscal_year)
        )
        """
    )

    # Insert the two rows that are actually needed to answer the question
    rows = [
        ("available-for-sale securities", 2007, 0.2),  # billions of dollars
        ("available-for-sale securities", 2008, 0.1),
    ]

    # Extra distracting rows – not necessary for the answer but add realism
    rows += [
        ("cash", 2007, 0.1),
        ("cash", 2008, 0.3),
        ("loans", 2007, 7.4),
        ("loans", 2008, 7.5),
    ]

    cur.executemany(
        "INSERT INTO consolidated_assets (asset_type, fiscal_year, amount) VALUES (?,?,?)",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    create_database(args.output)
