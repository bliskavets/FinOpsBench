import argparse
import sqlite3
from pathlib import Path

def create_connection(db_file: str):
    conn = sqlite3.connect(db_file)
    return conn


def init_db(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop the table if it exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS stock_performance")
    cur.execute(
        """
        CREATE TABLE stock_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            report_date TEXT NOT NULL,  -- ISO formatted date (YYYY-MM-DD)
            label TEXT NOT NULL,         -- Original label from the disclosure e.g. '12/14'
            total_return REAL NOT NULL   -- Indexed total return assuming $100 base at 12/13
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert only the data required to answer the question, but keep the schema generic."""
    cur = conn.cursor()

    # Source table values (copied from disclosure, only Royal Caribbean Cruises Ltd. rows)
    data_rows = [
        ("royal caribbean cruises ltd .", "2013-12-31", "12/13", 100.00),
        ("royal caribbean cruises ltd .", "2014-12-31", "12/14", 176.94),
        ("royal caribbean cruises ltd .", "2015-12-31", "12/15", 220.72),
        ("royal caribbean cruises ltd .", "2016-12-31", "12/16", 182.99),
        ("royal caribbean cruises ltd .", "2017-12-31", "12/17", 271.25),
        ("royal caribbean cruises ltd .", "2018-12-31", "12/18", 227.46),
    ]

    cur.executemany(
        """INSERT INTO stock_performance (company, report_date, label, total_return) VALUES (?, ?, ?, ?);""",
        data_rows,
    )
    conn.commit()


def main(db_path: str):
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = create_connection(db_path)
    try:
        init_db(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database file that will be generated.",
    )
    args = parser.parse_args()
    main(args.output)
