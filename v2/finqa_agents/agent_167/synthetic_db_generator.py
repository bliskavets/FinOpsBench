import argparse
import sqlite3
import os

"""
This script generates a minimal SQLite database that is sufficient to answer the
question: "what was the ratio of the impairment adjustment in 2001 compared to 2002".

Schema (very small at this stage):
1. financial_metrics
   - year INTEGER
   - metric TEXT
   - value REAL  (stored as ABSOLUTE dollar amount, i.e. 4800 not -4800)

Only the two rows that are strictly necessary to compute the ratio are inserted.
Later, in the *augmented* generator, we will greatly expand the schema and rows to
make the environment harder.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            year   INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            value  REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert only the data points required for the answer."""
    impairment_data = [
        (2001, "impairment_adjustment", 4800.0),  # 2001 absolute magnitude
        (2002, "impairment_adjustment", 9379.0),  # 2002 absolute magnitude
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO financial_metrics (year, metric, value) VALUES (?, ?, ?);",
        impairment_data,
    )
    conn.commit()


def main(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
