import argparse
import sqlite3
from datetime import datetime

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains the historical
# cumulative-return values ( on a $100-invested basis ) which are necessary to
# compute the answer for the question:
#     "What was the cumulative percentage return for the five years ended
#      September 30, 2011 for Apple Inc.?"
# -----------------------------------------------------------------------------

DATA = [
    # Apple Inc.
    ("Apple Inc.", "2006-09-30", 100.0),
    ("Apple Inc.", "2007-09-30", 199.0),
    ("Apple Inc.", "2008-09-30", 148.0),
    ("Apple Inc.", "2009-09-30", 241.0),
    ("Apple Inc.", "2010-09-30", 369.0),
    ("Apple Inc.", "2011-09-30", 495.0),

    # S&P 500 Composite Index
    ("S&P 500", "2006-09-30", 100.0),
    ("S&P 500", "2007-09-30", 116.0),
    ("S&P 500", "2008-09-30", 91.0),
    ("S&P 500", "2009-09-30", 85.0),
    ("S&P 500", "2010-09-30", 93.0),
    ("S&P 500", "2011-09-30", 94.0),

    # S&P Computer Hardware Index
    ("S&P Computer Hardware", "2006-09-30", 100.0),
    ("S&P Computer Hardware", "2007-09-30", 148.0),
    ("S&P Computer Hardware", "2008-09-30", 124.0),
    ("S&P Computer Hardware", "2009-09-30", 147.0),
    ("S&P Computer Hardware", "2010-09-30", 174.0),
    ("S&P Computer Hardware", "2011-09-30", 197.0),

    # Dow Jones U.S. Technology Index
    ("Dow Jones US Technology", "2006-09-30", 100.0),
    ("Dow Jones US Technology", "2007-09-30", 123.0),
    ("Dow Jones US Technology", "2008-09-30", 94.0),
    ("Dow Jones US Technology", "2009-09-30", 104.0),
    ("Dow Jones US Technology", "2010-09-30", 117.0),
    ("Dow Jones US Technology", "2011-09-30", 120.0),
]


def create_schema(cursor):
    """Create the minimal schema."""
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            date TEXT NOT NULL,          -- stored as ISO YYYY-MM-DD
            value REAL NOT NULL          -- cumulative $ value on a $100 basis
        );
        """
    )
    # An index to speed look-ups by company and date (useful later for tools)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_company_date ON cumulative_values(company, date);"
    )


def populate_data(cursor):
    """Insert the hard-coded synthetic rows."""
    cursor.executemany(
        "INSERT INTO cumulative_values (company, date, value) VALUES (?, ?, ?);",
        DATA,
    )


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        create_schema(cur)
        populate_data(cur)
        conn.commit()
    finally:
        conn.close()
    print(f"Synthetic database created at {db_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to SQLite DB file to create"
    )
    args = parser.parse_args()
    main(args.output)