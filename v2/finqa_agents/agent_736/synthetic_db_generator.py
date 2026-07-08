import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a synthetic SQLite database that contains just enough information
    to compute working capital for the year 2008.

    Schema chosen:
        balance_sheet(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            item TEXT NOT NULL,
            amount_millions INTEGER NOT NULL
        )

    Only the rows needed (and a few extra from the prompt table) are inserted.
    """

    # Remove an existing file so that reruns start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE balance_sheet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            item TEXT NOT NULL,
            amount_millions INTEGER NOT NULL
        );
        """
    )

    cur.execute("CREATE INDEX idx_balance_year_item ON balance_sheet(year, item);")

    # Populate with the values extracted from the scenario's markdown table
    data_rows = [
        (2008, "current assets", 164),
        (2008, "noncurrent assets", 103),
        (2008, "total assets", 267),
        (2008, "current liabilities", 62),
        (2008, "noncurrent liabilities", 199),
        (2008, "total liabilities", 261),
        (2008, "net assets held for sale", 6),
    ]

    cur.executemany(
        "INSERT INTO balance_sheet(year, item, amount_millions) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be generated.",
    )
    args = parser.parse_args()

    create_database(args.output)
