import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: str):
    """Create a SQLite database containing the weighted-average estimated fair values
    of stock options for the years 2010-2012. The table will be sufficient for
    calculating the required percentage decline between 2011 and 2012.
    """

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS option_fair_values;")

    # Create the table
    cur.execute(
        """
        CREATE TABLE option_fair_values (
            year INTEGER PRIMARY KEY,
            weighted_avg_estimated_fair_value REAL NOT NULL
        );
        """
    )

    # Insert the minimal set of rows required to answer the question
    data = [
        (2010, 5.28),
        (2011, 5.35),
        (2012, 4.77),
    ]
    cur.executemany(
        "INSERT INTO option_fair_values (year, weighted_avg_estimated_fair_value) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database for the environment.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()