import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: Path):
    """Create a synthetic SQLite database containing the minimal data
    required to compute the percent change in total recurring capital
    expenditures between 2006 and 2007.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (so generator is idempotent)
    cur.execute("DROP TABLE IF EXISTS capital_expenditures")

    # Create a simple table that stores totals per year
    cur.execute(
        """
        CREATE TABLE capital_expenditures (
            year INTEGER PRIMARY KEY,
            total INTEGER -- stored in thousands of dollars (as in the scenario)
        )
        """
    )

    # Insert the relevant rows
    expenditures = [
        (2006, 83000),  # from the scenario table
        (2007, 85936),
        (2008, 74814),
    ]
    cur.executemany("INSERT INTO capital_expenditures (year, total) VALUES (?, ?)", expenditures)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)


if __name__ == "__main__":
    main()
