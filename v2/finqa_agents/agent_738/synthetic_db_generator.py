import argparse
import sqlite3
from pathlib import Path

"""
This script creates a local SQLite database (`synthetic_finance.db` by default)
containing the minimum data necessary to answer the question:
"What percentage of the total contractual obligations at the end of fiscal 2007
are comprised of long-term debt?"

Schema (very small for the initial environment):
--------------------------------------------------------------------------
contractual_obligations  (
    fiscal_year      INTEGER,          -- e.g. 2007, 2006 …
    category         TEXT,             -- e.g. "long-term debt", "lease obligations" …
    total            REAL,             -- total amount (in millions of $)
    lt1              REAL,             -- < 1 year amount (in millions)
    y1_3             REAL,             -- 1-3 years
    y3_5             REAL,             -- 3-5 years
    after5           REAL              -- > 5 years
)
PRIMARY KEY is `(fiscal_year, category)` to avoid duplicates.

Only the 2007 data that are relevant for the answer (and some distractor
categories) are inserted.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            fiscal_year INTEGER NOT NULL,
            category TEXT NOT NULL,
            total REAL NOT NULL,
            lt1 REAL NOT NULL,
            y1_3 REAL NOT NULL,
            y3_5 REAL NOT NULL,
            after5 REAL NOT NULL,
            PRIMARY KEY (fiscal_year, category)
        );
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    data = [
        # fiscal_year, category, total, <1y, 1-3y, 3-5y, >5y  (all in millions USD)
        (2007, "long-term debt", 3575.4, 18.2, 48.5, 1226.9, 2281.8),
        (2007, "lease obligations", 456.6, 79.4, 137.3, 92.4, 147.5),
        (2007, "purchase obligations", 188.4, 57.5, 69.0, 59.0, 2.9),
        (2007, "total", 4220.4, 155.1, 254.8, 1378.3, 2432.2),
        # A few 2006 rows (distractors, not needed for the computation)
        (2006, "long-term debt", 3820.0, 20.0, 55.0, 1350.0, 2395.0),
        (2006, "total", 4457.0, 160.0, 270.0, 1490.0, 2537.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO contractual_obligations
        (fiscal_year, category, total, lt1, y1_3, y3_5, after5)
        VALUES (?, ?, ?, ?, ?, ?, ?)""",
        data,
    )
    conn.commit()


def build_database(path: Path):
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        insert_seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    # Ensure the parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Synthetic finance database created at {db_path}")


if __name__ == "__main__":
    main()