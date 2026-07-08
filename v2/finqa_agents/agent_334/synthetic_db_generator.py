import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator (step 2 – simple version)
# -----------------------------------------------------------------------------
# This script builds the *minimal* SQLite database necessary to answer the
# question:
#     "what percentage of total 10% (10%) sensitivity amount as of december 2013
#      is equity related?"
#
# The database contains a single table – `sensitivity_amounts` – that stores the
# 10% sensitivity amounts by asset category and year.  Only the rows required to
# compute the requested percentage are inserted.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the tables needed for the synthetic scenario."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sensitivity_amounts (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT    NOT NULL,
            year     INTEGER NOT NULL,
            amount   REAL    NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the data points extracted from the scenario's markdown table."""

    rows = [
        # category, year, amount (in millions)
        ("equity", 2013, 2256.0),
        ("equity", 2012, 2471.0),
        ("debt",   2013, 1522.0),
        ("debt",   2012, 1676.0),
        ("total",  2013, 3778.0),
        ("total",  2012, 4147.0),
    ]

    conn.executemany(
        "INSERT INTO sensitivity_amounts (category, year, amount) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite DB file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Build database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
