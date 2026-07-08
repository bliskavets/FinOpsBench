import argparse
import sqlite3
import os

DATA = [
    # region, year, acres (in thousands)
    ("u.s.", 2015, 211),
    ("u.s.", 2016, 150),
    ("u.s.", 2017, 94),
    ("e.g.", 2015, 36),
    ("e.g.", 2016, 2014),
    ("e.g.", 2017, 2014),
    ("other africa", 2015, 1950),
    ("other africa", 2016, 1502),
    ("other africa", 2017, 1089),
    ("total africa", 2015, 1986),
    ("total africa", 2016, 1502),
    ("total africa", 2017, 1089),
    ("other international", 2015, 88),
    ("other international", 2016, 2014),
    ("other international", 2017, 2014),
    ("total", 2015, 2285),
    ("total", 2016, 1652),
    ("total", 2017, 1183),
]


def create_db(db_path: str):
    # remove existing file if present to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a simple table for undeveloped acres
    cur.execute(
        """
        CREATE TABLE undeveloped_acres (
            region TEXT NOT NULL,
            year INTEGER NOT NULL,
            acres_thousands INTEGER NOT NULL,
            PRIMARY KEY (region, year)
        );
        """
    )

    # Insert data
    cur.executemany(
        "INSERT INTO undeveloped_acres (region, year, acres_thousands) VALUES (?, ?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
