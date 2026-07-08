import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: str):
    """Create a minimal SQLite database containing the pieces of information
    required to answer the question:
        "interest and dividend income was what percent of total other income in 2011?"

    Schema
    ------
    financials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,          -- e.g. "interest and dividend income"
        year     INTEGER NOT NULL,       -- e.g. 2011
        amount   REAL NOT NULL           -- numeric value stored without the $ sign
    )
    """

    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Remove the db if it exists so the script can be re-run deterministically
    if Path(db_path).exists():
        Path(db_path).unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE financials (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT    NOT NULL,
            year     INTEGER NOT NULL,
            amount   REAL    NOT NULL
        );
        """
    )

    # Data for 2009-2011, only the rows needed for the question.
    data = [
        ("interest and dividend income", 2011, 519),
        ("interest and dividend income", 2010, 311),
        ("interest and dividend income", 2009, 407),
        ("total other income and expense", 2011, 415),
        ("total other income and expense", 2010, 155),
        ("total other income and expense", 2009, 326),
        ("other expense net", 2011, -104),  # extra row from the table (not strictly needed but realistic)
        ("other expense net", 2010, -156),
        ("other expense net", 2009, -81),
    ]

    cur.executemany(
        "INSERT INTO financials (category, year, amount) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to create.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
