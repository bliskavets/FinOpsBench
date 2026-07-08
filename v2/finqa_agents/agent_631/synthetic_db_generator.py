import argparse
import os
import sqlite3

"""
This script generates a very small synthetic SQLite database that represents
Hologic's purchase-price allocation for the AEG acquisition.  Only the data
necessary to compute the share of goodwill in the total estimated purchase
price is stored.  Later tools will provide controlled access to these data.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

ALLOCATIONS = [
    ("net tangible assets acquired as of May 2 2006", 24800.0),
    ("in-process research and development", 600.0),
    ("developed technology and know how", 1900.0),
    ("customer relationship", 800.0),
    ("trade name", 400.0),
    ("deferred income taxes", -3000.0),  # negative because of deferred tax asset
    ("goodwill", 5800.0),
    ("estimated purchase price", 31300.0),
]

def build_database(db_path: str = DEFAULT_DB_PATH):
    # Remove existing file to guarantee idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Single table holding the allocation lines
    cur.execute(
        """
        CREATE TABLE purchase_price_allocation (
            component TEXT PRIMARY KEY,
            amount    REAL NOT NULL
        );
        """
    )

    cur.executemany(
        "INSERT INTO purchase_price_allocation (component, amount) VALUES (?, ?);",
        ALLOCATIONS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Where to write the SQLite database file.")
    args = parser.parse_args()

    build_database(args.output)

if __name__ == "__main__":
    main()
