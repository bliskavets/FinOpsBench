import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create SQLite database with a single table that stores risk-weighted assets by year."""

    # Remove existing db if any to make generation idempotent when the script is re-run.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema: one row per year for the metric we care about.
    cur.execute(
        """
        CREATE TABLE risk_weighted_assets (
            year INTEGER PRIMARY KEY,
            value_millions INTEGER NOT NULL
        );
        """
    )

    # Insert the two years needed for answering the question.
    data = [
        (2012, 399_928),  # as of December 2012 (in millions)
        (2011, 457_027),  # as of December 2011 (in millions)
    ]
    cur.executemany("INSERT INTO risk_weighted_assets (year, value_millions) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for testing.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
