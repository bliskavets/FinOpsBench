import argparse
import sqlite3
import os


def generate_db(path: str):
    """Create a minimal SQLite DB containing goodwill allocation figures
    for 2012 and 2013 that are necessary to answer the question.
    """
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop the table if it already exists for idempotency
    cur.execute("DROP TABLE IF EXISTS goodwill_allocations")

    # Create schema
    cur.execute(
        """
        CREATE TABLE goodwill_allocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporting_unit TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL
        )
        """
    )

    # Insert the rows extracted from the narrative table
    rows = [
        ("Retail Brokerage", 2013, 1791.8),
        ("Retail Brokerage", 2012, 1791.8),
        ("Market Making", 2013, 2014.0),  # value appears as 2014 in the narrative
        ("Market Making", 2012, 142.4),
        ("Total Goodwill", 2013, 1791.8),
        ("Total Goodwill", 2012, 1934.2),
    ]

    cur.executemany(
        "INSERT INTO goodwill_allocations (reporting_unit, year, amount_millions) VALUES (?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored.",
    )
    args = parser.parse_args()

    generate_db(args.output)
