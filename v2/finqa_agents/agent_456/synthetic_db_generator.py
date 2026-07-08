import sqlite3
import argparse
import os

def create_schema(conn):
    cur = conn.cursor()

    # Table storing the fleet information by line of business.  The minimum
    # set of columns required for this task is the business line name and the
    # approximate number of vehicles.  We also store the average age just to
    # stay close to the original disclosure.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            line_of_business TEXT NOT NULL UNIQUE,
            num_vehicles INTEGER NOT NULL,
            avg_age REAL
        );
        """
    )
    conn.commit()


def populate_data(conn):
    cur = conn.cursor()

    # The figures mirror the numbers referenced in the original scenario.
    data = [
        ("residential", 7200, 7.5),
        ("small-container", 4600, 7.1),
        ("large-container", 4150, 8.8),  # note: 4,150 as used in step-1 code
        ("total", 15900, 7.7),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO fleet (line_of_business, num_vehicles, avg_age) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure we start from a clean slate when re-running the generator.
    db_path = args.output
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
