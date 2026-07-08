import argparse
import sqlite3
import os

# Raw data replicated from scenario table for database population
DATA_2006 = {
    "consumer foods": 6504,
    "food and ingredients": 3189,
    "trading and merchandising": 1186,
    "international foods": 603,
    "total": 11482,
}

# You can optionally store other years here if needed in the future
DATA_2005 = {
    "consumer foods": 6598,
    "food and ingredients": 2986,
    "trading and merchandising": 1224,
    "international foods": 576,
    "total": 11384,
}

def build_database(db_path: str):
    # Remove if exists to ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a simple table capturing segment-level net sales by fiscal year
    cur.execute(
        """
        CREATE TABLE segment_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            segment TEXT NOT NULL,
            net_sales INTEGER NOT NULL
        );
        """
    )

    # Insert 2006 data
    for segment, sales in DATA_2006.items():
        cur.execute(
            "INSERT INTO segment_sales (fiscal_year, segment, net_sales) VALUES (?, ?, ?)",
            (2006, segment, sales),
        )

    # Insert 2005 data (to add some irrelevant rows and slight complexity)
    for segment, sales in DATA_2005.items():
        cur.execute(
            "INSERT INTO segment_sales (fiscal_year, segment, net_sales) VALUES (?, ?, ?)",
            (2005, segment, sales),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()