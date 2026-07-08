import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create a minimal SQLite database containing share repurchase data
    necessary to answer the question.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create the single table that holds the figures we care about.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_repurchases (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL,
            average_cost_per_share REAL,
            total_cost_millions REAL
        );
        """
    )

    # 2. Purge any existing contents in case the script is re-run.
    cur.execute("DELETE FROM share_repurchases;")

    # 3. Insert the three rows we need.
    data = [
        (2016, 36.6, 165.88, 6069),
        (2015, 22.1, 189.41, 4195),
        (2014, 31.4, 171.79, 5469),
    ]

    cur.executemany(
        "INSERT INTO share_repurchases (year, amount_millions, average_cost_per_share, total_cost_millions) VALUES (?,?,?,?);",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    create_db(Path(args.output))
