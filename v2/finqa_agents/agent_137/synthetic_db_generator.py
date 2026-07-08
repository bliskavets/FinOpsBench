import argparse
import sqlite3

# ----------------------------------------------------------------------------
# Synthetic Database Generator (Initial Version)
# ----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains exactly the
# information required to answer the question:
#     "What was the ratio of the foreign exchange net derivative receivables
#      in 2016 to 2015?"
# The schema purposefully stays compact for the initial stage.  A single table
# `derivative_receivables` stores the category, year and corresponding value
# (in millions of USD) of net derivative receivables.  Only the necessary rows
# are inserted.
# ----------------------------------------------------------------------------

def build_database(path: str) -> None:
    """Create the SQLite database with the required schema and seed data."""
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Ensure idempotency when re-running the generator
    cur.execute("DROP TABLE IF EXISTS derivative_receivables;")

    # Create schema
    cur.execute(
        """
        CREATE TABLE derivative_receivables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL  -- value stored in millions USD
        );
        """
    )

    # Insert only the rows needed for the current task
    data = [
        ("foreign exchange", 2016, 23271.0),
        ("foreign exchange", 2015, 17177.0),
    ]
    cur.executemany(
        "INSERT INTO derivative_receivables (category, year, value) VALUES (?,?,?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
