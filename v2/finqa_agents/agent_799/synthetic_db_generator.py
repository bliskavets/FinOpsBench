import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator (minimal version).
This generator creates the smallest SQLite schema that still allows us to
answer the target question:
    "For how many common stock shares did the company pay dividends in 2012 (in millions)?"

The answer can be derived from two independent data points:
1. The *aggregate* cash amount paid as dividends during fiscal 2012 (in millions USD).
2. The *per-share* dividend amounts declared for each quarterly dividend in fiscal 2012.

Schema
------
1. per_share_dividends
   • fiscal_year          INTEGER  (e.g., 2012)
   • quarter              INTEGER  (1-based index 1..4)
   • per_share_amount_usd REAL     (e.g., 0.09)

2. total_dividends
   • fiscal_year                  INTEGER PRIMARY KEY
   • total_dividends_millions_usd REAL

Only the rows necessary to compute the 2012 figure are inserted. (Rows for
other years will be added in the augmented generator later.)
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Data to seed the database
# ---------------------------------------------------------------------------

PER_SHARE_DIVIDENDS_2012 = [
    # (quarter, amount USD)
    (1, 0.09),
    (2, 0.09),
    (3, 0.09),
    (4, 0.08),
]

TOTAL_DIVIDENDS_2012_MILLIONS = 438.0

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS per_share_dividends (
            fiscal_year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            per_share_amount_usd REAL NOT NULL,
            PRIMARY KEY (fiscal_year, quarter)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS total_dividends (
            fiscal_year INTEGER PRIMARY KEY,
            total_dividends_millions_usd REAL NOT NULL
        );
        """
    )

    conn.commit()


def seed_minimal_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert per-share dividends for fiscal 2012
    cur.executemany(
        """
        INSERT OR IGNORE INTO per_share_dividends (fiscal_year, quarter, per_share_amount_usd)
        VALUES (2012, ?, ?);
        """,
        PER_SHARE_DIVIDENDS_2012,
    )

    # Insert aggregate dividend amount for fiscal 2012
    cur.execute(
        """
        INSERT OR IGNORE INTO total_dividends (fiscal_year, total_dividends_millions_usd)
        VALUES (2012, ?);
        """,
        (TOTAL_DIVIDENDS_2012_MILLIONS,),
    )

    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic SQLite DB for the dividend-related financial scenario.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Output path for the SQLite database file (default: synthetic_finance.db)")
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create / overwrite DB
    conn = sqlite3.connect(db_path)

    try:
        init_schema(conn)
        seed_minimal_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
