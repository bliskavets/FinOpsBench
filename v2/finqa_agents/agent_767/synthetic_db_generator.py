import argparse
import sqlite3
import os

def create_database(db_path: str):
    # Remove existing DB to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table to hold the quarterly repurchase data (in thousands of shares)
    cur.execute(
        """
        CREATE TABLE repurchase_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT NOT NULL,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            shares_purchased_thousands INTEGER NOT NULL
        )
        """
    )

    # Data for the 4th quarter of 2018 (matching the scenario)
    data_rows = [
        ("October", 2018, 4, 1204),
        ("November", 2018, 4, 1491),
        ("December", 2018, 4, 3458)
    ]

    cur.executemany(
        """INSERT INTO repurchase_data (month, year, quarter, shares_purchased_thousands)
               VALUES (?, ?, ?, ?)""",
        data_rows,
    )

    # Optionally, store the pre-calculated total row to mirror the disclosure table
    cur.execute(
        """INSERT INTO repurchase_data (month, year, quarter, shares_purchased_thousands)
               VALUES (?, ?, ?, ?)""",
        ("Total", 2018, 4, 6153),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for repurchase data")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB path")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()