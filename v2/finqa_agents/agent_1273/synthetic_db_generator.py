import argparse
import sqlite3
from pathlib import Path

# Values derived from scenario narrative
DATA = [
    (2007, 10.2),  # in millions
    (2008, 18.9),
    (2009, 29.4),
]

def create_db(db_path: Path):
    """Create an SQLite database populated with employee share-purchase data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to keep script idempotent
    cur.execute("DROP TABLE IF EXISTS employee_share_purchases")

    # Create table
    cur.execute(
        """
        CREATE TABLE employee_share_purchases (
            year INTEGER PRIMARY KEY,
            shares_million REAL -- number of shares purchased by employees (in millions)
        )
        """
    )

    # Insert synthetic data rows
    cur.executemany(
        "INSERT INTO employee_share_purchases (year, shares_million) VALUES (?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)


if __name__ == "__main__":
    main()
