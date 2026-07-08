import argparse
import sqlite3
import os

# ---------------------
# Synthetic DB Generator
# ---------------------
# The purpose of this script is to create a minimal SQLite database that
# contains just enough information to calculate the number of shares
# available for basic EPS for the year ended December 31, 2008.
#
# Schema (very small on purpose at this stage):
#   Table: financials
#       id      INTEGER PRIMARY KEY AUTOINCREMENT
#       year    INTEGER  -- calendar year of the figure (e.g. 2008)
#       metric  TEXT     -- unique identifier for the financial metric
#       value   REAL     -- numeric value of the metric (expressed the same way
#                           as in source, e.g. income in millions, EPS as $)
#
# Two metrics are needed for the baseline environment:
#   1. income_from_continuing_operations_available_to_common_stockholders
#      (in millions of dollars)
#   2. basic_earnings_per_share (in dollars per share)
#
# These figures are stored for both 2008 and 2007 so the DB does not look
# trivially minimal.
# ---------------------------------------------------------------------------

def create_connection(db_path: str):
    """Create a SQLite connection (overwrites existing file)."""
    # Ensure any old file is removed for a fresh run
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create required tables."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic rows relevant to the task (plus a few extras)."""
    rows = [
        # Year 2008
        (2008, "income_from_continuing_operations_available_to_common_stockholders", 285.7),
        (2008, "basic_earnings_per_share", 0.76),
        (2008, "diluted_earnings_per_share", 0.75),
        (2008, "revenue", 9362.2),
        # Year 2007 (noise + potential future use)
        (2007, "income_from_continuing_operations_available_to_common_stockholders", 423.2),
        (2007, "basic_earnings_per_share", 1.10),
        (2007, "diluted_earnings_per_share", 1.09),
        (2007, "revenue", 9244.9),
    ]

    conn.executemany(
        "INSERT INTO financials (year, metric, value) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


# ---------------------
# Main entrypoint
# ---------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
