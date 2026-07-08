import argparse
import os
import sqlite3
from pathlib import Path


def create_database(db_path: str):
    # ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # remove existing database so we start fresh each time
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # create minimal table for the task
    cur.execute(
        """
        CREATE TABLE geographic_revenues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            revenue_thousands INTEGER NOT NULL
        )
        """
    )

    # insert the core rows necessary to answer the question
    data = [
        ("North America", 2011, 1383346),
        ("Other Foreign Countries", 2011, 89338),
        ("Total Net Revenues", 2011, 1472684),
        # A few rows for another year (they are not strictly required but make the DB look realistic)
        ("North America", 2010, 997816),
        ("Other Foreign Countries", 2010, 66111),
        ("Total Net Revenues", 2010, 1063927),
    ]

    cur.executemany(
        "INSERT INTO geographic_revenues (region, fiscal_year, revenue_thousands) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    create_database(args.output)
