import argparse
import sqlite3

# Synthetic Database Generator for Airline Employee Counts
# -------------------------------------------------------
# This script builds a small SQLite database that mirrors the information
# contained in the employment table embedded in the scenario description.
# Only the data required to answer the question (percentage of passenger
# service personnel out of total employees) is inserted, but the full table
# is replicated so that higher-hop reasoning over multiple categories is
# still possible in later steps if needed.


def create_schema(conn: sqlite3.Connection):
    """Create the schema required for the synthetic environment."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS employee_counts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT UNIQUE,
            mainline_operations INTEGER,
            wholly_owned_regional_carriers INTEGER,
            total INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the rows that correspond to the markdown table."""
    rows = [
        ("pilots and flight crew training instructors", 13100, 3200, 16300),
        ("flight attendants", 24100, 1900, 26000),
        ("maintenance personnel", 14400, 1800, 16200),
        ("fleet service personnel", 16100, 3200, 19300),
        ("passenger service personnel", 16500, 7100, 23600),
        ("administrative and other", 14700, 2400, 17100),
        ("total", 98900, 19600, 118500),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO employee_counts
            (category, mainline_operations, wholly_owned_regional_carriers, total)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite database for the airline employee scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
