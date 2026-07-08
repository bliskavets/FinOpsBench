import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create a minimal SQLite database containing the figures
    necessary to compute the percent change in net revenue between
    2016 and 2017.

    Schema
    ------
    net_revenue
        year               INTEGER  (e.g., 2016)
        amount_millions    REAL      Net revenue for that year in USD millions
    """
    # Ensure parent directories exist
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Connect (this will create the file if it does not exist)
    with sqlite3.connect(db_path) as con:
        cur = con.cursor()

        # Drop the table if it already exists to make the generator idempotent
        cur.execute("DROP TABLE IF EXISTS net_revenue;")

        # Create the table
        cur.execute(
            """
            CREATE TABLE net_revenue (
                year             INTEGER PRIMARY KEY,
                amount_millions  REAL NOT NULL
            );
            """
        )

        # Insert the two records that matter for the task
        rows = [
            (2016, 1542.0),  # 2016 net revenue in millions
            (2017, 1469.0),  # 2017 net revenue in millions
        ]
        cur.executemany("INSERT INTO net_revenue (year, amount_millions) VALUES (?, ?);", rows)

        # Commit changes
        con.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance SQLite database with minimal data "
                    "needed to answer the question about percent change in net revenue."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written. Defaults to ./synthetic_finance.db",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)


if __name__ == "__main__":
    main()
