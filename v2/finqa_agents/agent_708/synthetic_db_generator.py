import argparse
import sqlite3

"""
Synthetic Database Generator for the initial environment (step 2).
This script creates a lightweight SQLite database that contains only the
information strictly required to answer the ratio question:
    ratio = cash_generated_by_operating_activities_2010 / free_cash_flow_2010
The schema is purposely kept minimal – a single table named "metrics" where
financial metrics are stored in billions of USD.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the metrics table."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            year INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            amount REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )
    conn.commit()


def populate_initial_data(conn: sqlite3.Connection):
    """Insert the minimal set of rows required to compute the desired ratio."""
    data = [
        # year, metric, amount (in billions USD)
        (2010, "cash_generated_by_operating_activities", 4.5),
        (2010, "free_cash_flow", 1.4),
        # Extra rows for other years (harmless noise, not necessary yet)
        (2009, "cash_generated_by_operating_activities", 3.2),
        (2009, "free_cash_flow", 0.699),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO metrics (year, metric, amount) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB containing minimal finance metrics."
    )
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    # Create and populate the database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_initial_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
