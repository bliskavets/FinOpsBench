import argparse
import sqlite3
import os

"""
Synthetic Database Generator (Step 2)
------------------------------------
This script builds a minimal SQLite database that contains the information
needed to answer the question:

    "In 2012 what was the percent of the adjustments related to AOCI for AFS
     securities and defined benefit pension and OPEB plans as part of the Tier 1
     common under Basel I rules?"

Schema (v1 – non-augmented):

    TABLE financial_metrics
    -------------------------------------------
    id INTEGER PRIMARY KEY AUTOINCREMENT
    year INTEGER NOT NULL
    metric TEXT NOT NULL              -- e.g. "tier1_common_basel_i"
    value REAL NOT NULL               -- numeric value, stored as plain number

Only the metrics strictly necessary for computing the required percentage are
inserted for year 2012.
"""

# ---------------------------------------------------------------------------
# Hard-coded synthetic values (taken from scenario’s table)
# ---------------------------------------------------------------------------
DATA_2012 = [
    (2012, "tier1_common_basel_i", 140342),
    (2012, "adjustments_aoci_afs_pension_opeb", 4077),
]


def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection, deleting the file first if it exists."""
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create required tables for the synthetic finance DB."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows for the 2012 metrics."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, value) VALUES (?, ?, ?);",
        DATA_2012,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for Basel I/III metrics question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Synthetic database generated at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
