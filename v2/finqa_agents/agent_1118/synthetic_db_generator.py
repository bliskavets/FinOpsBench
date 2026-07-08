import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# Synthetic Database Generator (baseline version)
# -----------------------------------------------------------------------------
# This script creates a lightweight SQLite database that contains only the
# information necessary to compute the percentage of total minimum lease
# payments that are due in 2016.  Two tables are created:
#   1. lease_payments                – periodic minimum lease payments (millions)
#   2. total_minimum_lease_payments  – aggregate totals for each lease type
# -----------------------------------------------------------------------------

def create_connection(db_path: str):
    """Create a SQLite connection (overwrites file if it already exists)."""
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    # Remove existing file so we always start fresh
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table 1: annual (or later-years) minimum lease payments
    cur.execute(
        """
        CREATE TABLE lease_payments (
            year TEXT PRIMARY KEY,
            operating REAL NOT NULL,
            capital   REAL NOT NULL
        );
        """
    )

    # Table 2: total minimum lease payments per lease type (all years combined)
    cur.execute(
        """
        CREATE TABLE total_minimum_lease_payments (
            lease_type TEXT PRIMARY KEY,   -- 'operating' or 'capital'
            amount     REAL NOT NULL       -- in millions
        );
        """
    )

    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert periodic lease payments (amounts in millions)
    lease_rows = [
        ("2016",        491, 217),
        ("2017",        446, 220),
        ("2018",        371, 198),
        ("2019",        339, 184),
        ("2020",        282, 193),
        ("later years", 1501, 575),
    ]
    cur.executemany(
        "INSERT INTO lease_payments (year, operating, capital) VALUES (?, ?, ?);",
        lease_rows,
    )

    # Insert total minimum lease payments
    total_rows = [
        ("operating", 3430),
        ("capital",   1587),
    ]
    cur.executemany(
        "INSERT INTO total_minimum_lease_payments (lease_type, amount) VALUES (?, ?);",
        total_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for lease question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()

    print(f"Synthetic database created at {os.path.abspath(args.output)}")


if __name__ == "__main__":
    main()
