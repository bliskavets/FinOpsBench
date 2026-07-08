import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: str):
    """Create a minimal SQLite DB containing the data necessary to answer
    the question about the percent change in average Daily Earnings at Risk
    (de@r) from 2001 to 2002.
    """

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists to allow re-runs
    cur.execute("DROP TABLE IF EXISTS dear_metrics;")

    # A simple schema capturing the metrics we need
    cur.execute(
        """
        CREATE TABLE dear_metrics (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,          -- e.g., 'average', 'end_of_period'
            value_million REAL NOT NULL,   -- value expressed in million dollars
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Insert only the rows that are actually required for the calculation
    rows = [
        (2001, "average", 6.4),  # Average de@r for 2001 (in million $)
        (2002, "average", 10.8), # Average de@r for 2002 (in million $)
        (2001, "end_of_period", 5.5),  # included for completeness / extra data
        (2002, "end_of_period", 15.2), # included for completeness / extra data
    ]

    cur.executemany("INSERT INTO dear_metrics VALUES (?, ?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for de@r question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
