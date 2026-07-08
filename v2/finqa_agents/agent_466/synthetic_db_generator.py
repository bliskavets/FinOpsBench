import argparse
import sqlite3
import os

# Values extracted from the scenario’s table (in millions USD)
DATA = [
    (2016, 30790.0),
    (2017, 32730.0),
    (2018, 36616.0)  # keep 2018 for completeness even if not strictly required
]

def build_database(db_path: str):
    # Remove old db if exists to guarantee fresh build
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Only one table is strictly necessary at this stage
    cur.execute(
        """
        CREATE TABLE net_revenues (
            year INTEGER PRIMARY KEY,
            amount_millions REAL
        );
        """
    )

    # Insert data rows
    cur.executemany("INSERT INTO net_revenues(year, amount_millions) VALUES (?, ?);", DATA)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for testing.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite db file to create.")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()