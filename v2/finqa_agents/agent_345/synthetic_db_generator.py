import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create a minimal SQLite database that stores liabilities for interest and penalties.

    The database contains a single table:
        interest_penalty_liabilities(year INTEGER PRIMARY KEY, liability_million REAL)

    Only the rows that are required to answer the current question are inserted. Extra
    rows (e.g., 2016 and 2018) are present so that the table is not trivially small.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Ensure fresh file has no leftover schema
    cur.execute("DROP TABLE IF EXISTS interest_penalty_liabilities;")

    # Create schema
    cur.execute(
        """
        CREATE TABLE interest_penalty_liabilities (
            year INTEGER PRIMARY KEY,
            liability_million REAL
        );
        """
    )

    # Populate with synthetic but logically consistent data
    rows = [
        (2016, 1.0),  # From scenario: $1 million liability at 2016 year-end
        (2017, 0.0),  # From scenario: no material liability at 2017 year-end → 0
        (2018, 1.0),  # From scenario: $1 million liability at 2018 year-end
    ]
    cur.executemany("INSERT INTO interest_penalty_liabilities VALUES (?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for liability question")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()
