import argparse
import sqlite3
import os


def generate_database(path: str):
    """Create a minimal SQLite database that stores the yearly cash dividends declared
    for Republic Services, Inc. between 2016-2018.
    The values are stored in millions of USD.
    """

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # (Re)create the database file
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. Create schema
    cur.execute(
        """
        CREATE TABLE dividends (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL -- cash dividends declared, in millions USD
        );
        """
    )

    # 2. Populate table with the three years we care about
    dividend_rows = [
        (2018, 468.4),
        (2017, 446.3),
        (2016, 423.8),
    ]
    cur.executemany("INSERT INTO dividends (year, amount_million) VALUES (?, ?);", dividend_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for dividend question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
