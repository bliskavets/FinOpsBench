import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create a SQLite database with the minimal structure needed to answer the question.
    The database will contain a single table holding the repurchase-reserve year-end
    balances for the relevant years.
    """

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create table. We include only the columns that are essential for the task
    # in this basic version of the environment.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_reserve (
            year INTEGER PRIMARY KEY,
            balance_end_of_year INTEGER -- value is already in millions
        )
        """
    )

    # Populate the table with the two years that matter for the question.
    data = [
        (2008, 75),  # balance at the end of 2008 (in millions)
        (2009, 482)  # balance at the end of 2009 (in millions)
    ]
    cursor.executemany(
        "INSERT OR REPLACE INTO repurchase_reserve (year, balance_end_of_year) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)


if __name__ == "__main__":
    main()
