import argparse
import sqlite3
from pathlib import Path


CADENCE_DATA = {
    "1/3/2009": 100.00,
    "1/2/2010": 155.99,
    "1/1/2011": 215.10,
    "12/31/2011": 270.83,
    "12/29/2012": 350.00,
}

NASDAQ_DATA = {
    "1/3/2009": 100.00,
    "1/2/2010": 139.32,
    "1/1/2011": 164.84,
    "12/31/2011": 167.06,
    "12/29/2012": 187.66,
}

SP400_IT_DATA = {
    "1/3/2009": 100.00,
    "1/2/2010": 151.58,
    "1/1/2011": 198.02,
    "12/31/2011": 174.88,
    "12/29/2012": 201.26,
}


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A single table is enough for this basic version.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            date TEXT NOT NULL,
            cumulative_value REAL NOT NULL
        );
        """
    )
    conn.commit()


def insert_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    for date, value in CADENCE_DATA.items():
        cur.execute(
            "INSERT INTO cumulative_returns (entity, date, cumulative_value) VALUES (?, ?, ?)",
            ("Cadence Design Systems, Inc.", date, value),
        )
    # We also insert the benchmark index data even though it is not strictly needed to answer the current question.
    for date, value in NASDAQ_DATA.items():
        cur.execute(
            "INSERT INTO cumulative_returns (entity, date, cumulative_value) VALUES (?, ?, ?)",
            ("NASDAQ Composite Index", date, value),
        )
    for date, value in SP400_IT_DATA.items():
        cur.execute(
            "INSERT INTO cumulative_returns (entity, date, cumulative_value) VALUES (?, ?, ?)",
            ("S&P 400 Information Technology", date, value),
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        required=True,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        insert_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
