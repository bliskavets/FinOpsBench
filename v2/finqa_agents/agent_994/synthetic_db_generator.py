import argparse
import sqlite3
import os


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path"""
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create necessary tables for the financial scenario."""
    cur = conn.cursor()

    # Table to store yearly indexed performance (base $100) for each company / index
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_performance (
            company TEXT NOT NULL,
            year INTEGER NOT NULL,
            index_value REAL NOT NULL,
            PRIMARY KEY (company, year)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert synthetic data required to answer the question."""
    data = [
        ("Teleflex Incorporated", 2012, 100.0),
        ("Teleflex Incorporated", 2013, 134.0),
        ("Teleflex Incorporated", 2014, 166.0),
        ("Teleflex Incorporated", 2015, 192.0),
        ("Teleflex Incorporated", 2016, 237.0),
        ("Teleflex Incorporated", 2017, 368.0),
        # A few distractor rows (indices) to make the DB look more realistic
        ("S&P 500 Index", 2012, 100.0),
        ("S&P 500 Index", 2013, 132.0),
        ("S&P 500 Index", 2014, 151.0),
        ("S&P 500 Index", 2015, 153.0),
        ("S&P 500 Index", 2016, 171.0),
        ("S&P 500 Index", 2017, 208.0),
        ("S&P 500 HealthCare Equipment & Supply Index", 2012, 100.0),
        ("S&P 500 HealthCare Equipment & Supply Index", 2013, 128.0),
        ("S&P 500 HealthCare Equipment & Supply Index", 2014, 161.0),
        ("S&P 500 HealthCare Equipment & Supply Index", 2015, 171.0),
        ("S&P 500 HealthCare Equipment & Supply Index", 2016, 181.0),
        ("S&P 500 HealthCare Equipment & Supply Index", 2017, 238.0),
    ]

    cur = conn.cursor()
    cur.executemany(
        """INSERT OR REPLACE INTO stock_performance (company, year, index_value) VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    # Remove existing DB if present to start from a clean slate
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()