import argparse
import os
import sqlite3


def create_db(path: str):
    """Create a minimal SQLite database that holds rental-expense amounts.

    The schema is intentionally concise at this stage.  We only store the
    data needed to compute the percentage change in rental expense between
    2006 and 2007.
    """
    # Remove any pre-existing DB so that reruns start from a clean slate.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1️⃣  Create schema.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE rental_expense (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL  -- stored in millions of USD
        );
        """
    )

    # ------------------------------------------------------------------
    # 2️⃣  Populate with the figures from the narrative.
    # ------------------------------------------------------------------
    data = [
        (2005, 12.2),
        (2006, 18.6),
        (2007, 27.4),
    ]
    cur.executemany("INSERT INTO rental_expense (year, amount_millions) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the LKQ rental-expense scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    create_db(args.output)
