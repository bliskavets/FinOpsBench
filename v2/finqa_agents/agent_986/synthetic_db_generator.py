import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script creates a tiny SQLite database that mirrors the contractual
# obligation table described in the scenario.  The goal is to have exactly the
# information required to compute the share of purchase obligations in the
# company’s total contractual payments.
# -----------------------------------------------------------------------------

RAW_ROWS = [
    # category, <1y, 1-3y, 4-5y, >5y, total
    ("long-term debt",          0,   2500, 6000,  8500, 17000),
    ("operating leases",       610,   1200, 1056,  1855,  4721),
    ("purchase obligations", 18616,      0,    0,     0, 18616),
    ("other obligations",     1081,    248,   16,     3,  1348),
    ("total",                20307,   3948, 7072, 10358, 41685),
]


def create_table(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category        TEXT NOT NULL UNIQUE,
            payments_lt_1y  INTEGER NOT NULL,
            payments_1_3y   INTEGER NOT NULL,
            payments_4_5y   INTEGER NOT NULL,
            payments_gt_5y  INTEGER NOT NULL,
            total           INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO contractual_obligations (
            category, payments_lt_1y, payments_1_3y, payments_4_5y,
            payments_gt_5y, total
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        RAW_ROWS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure fresh build

    conn = sqlite3.connect(db_path)
    try:
        create_table(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
