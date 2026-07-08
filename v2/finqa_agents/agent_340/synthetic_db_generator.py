import argparse
import sqlite3
from datetime import datetime

"""
Synthetic Database Generator for the financial scenario.
Creates a local SQLite database containing yearly cumulative
 total return values for several market indices and Apple Inc.
Only the information that is required to solve the task is stored,
 but a few extra (non-essential) rows are added so the DB looks realistic.
"""

APPLE_DATA = {
    "2007-09-30": 100.0,
    "2008-09-30": 74.0,
    "2009-09-30": 121.0,
    "2010-09-30": 185.0,
    "2011-09-30": 248.0,
    "2012-09-30": 437.0,
}

SP500_DATA = {
    "2007-09-30": 100.0,
    "2008-09-30": 78.0,
    "2009-09-30": 73.0,
    "2010-09-30": 80.0,
    "2011-09-30": 81.0,
    "2012-09-30": 105.0,
}

HARDWARE_DATA = {
    "2007-09-30": 100.0,
    "2008-09-30": 84.0,
    "2009-09-30": 99.0,
    "2010-09-30": 118.0,
    "2011-09-30": 134.0,
    "2012-09-30": 214.0,
}

TECH_DATA = {
    "2007-09-30": 100.0,
    "2008-09-30": 76.0,
    "2009-09-30": 85.0,
    "2010-09-30": 95.0,
    "2011-09-30": 98.0,
    "2012-09-30": 127.0,
}

data_sets = [
    ("Apple Inc.", APPLE_DATA),
    ("S&P 500", SP500_DATA),
    ("S&P Computer Hardware", HARDWARE_DATA),
    ("Dow Jones US Technology", TECH_DATA),
]

def create_tables(conn: sqlite3.Connection):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            as_of DATE NOT NULL,
            cumulative_total REAL NOT NULL,
            UNIQUE(company, as_of)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    for company, data in data_sets:
        for date_str, val in data.items():
            # Validate date format (YYYY-MM-DD)
            datetime.strptime(date_str, "%Y-%m-%d")
            conn.execute(
                "INSERT OR IGNORE INTO cumulative_returns (company, as_of, cumulative_total) VALUES (?,?,?)",
                (company, date_str, val),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
