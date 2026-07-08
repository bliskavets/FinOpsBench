import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic DB Generator (basic version)
# -----------------------------------------------------------------------------
# This script builds the minimal SQLite database that is necessary to answer
# the question:
# "What percentage of total net revenues in the institutional client services
#  segment was due to fixed income currency and commodities client execution in
#  2014?"
#
# We model the relevant information with a single table `operating_results`
# containing one row per (metric, year) pair. Storing the data in a
# three-dimensional form (metric, year, value) keeps the schema simple yet
# expressive enough for aggregation and filtering.
# -----------------------------------------------------------------------------

def build_schema(cursor: sqlite3.Cursor) -> None:
    """Create the database schema."""
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )


def populate_data(cursor: sqlite3.Cursor) -> None:
    """Insert the minimal set of rows required to answer the question."""
    # Data extracted from the scenario table (amounts in millions USD)
    data = [
        ("fixed income currency and commodities client execution", 2015, 7322),
        ("fixed income currency and commodities client execution", 2014, 8461),
        ("fixed income currency and commodities client execution", 2013, 8651),
        ("total net revenues", 2015, 15151),
        ("total net revenues", 2014, 15197),
        ("total net revenues", 2013, 15721),
    ]

    cursor.executemany(
        "INSERT INTO operating_results (metric, year, amount_millions) VALUES (?,?,?)",
        data,
    )


def generate_database(path: str) -> None:
    """Create and populate the SQLite database at *path*."""
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        build_schema(cur)
        populate_data(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    generate_database(args.output)
