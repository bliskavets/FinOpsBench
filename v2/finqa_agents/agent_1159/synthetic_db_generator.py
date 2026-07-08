import argparse
import sqlite3
from pathlib import Path

# Synthetic database generator for the performance-graph scenario.
# The generated database contains only the information required to compute
# the cumulative percentage return for Edwards Lifesciences over the
# five-year period ending 2013.
#
# Tables
# -------
# cumulative_returns
#   company TEXT   – name of the security / index
#   year    INTEGER– fiscal year
#   return  REAL   – cumulative total return assuming $100 invested 31-Dec-2008
#
# Only a handful of rows are inserted – the ones that are necessary for the
# task plus a few distractors so that an agent cannot trivially guess the
# answer from the first row.

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            company TEXT NOT NULL,
            year    INTEGER NOT NULL,
            return  REAL NOT NULL,
            PRIMARY KEY (company, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows required for the task."""

    data = [
        # Edwards Lifesciences
        ("edwards lifesciences", 2009, 158.05),
        ("edwards lifesciences", 2010, 294.23),
        ("edwards lifesciences", 2011, 257.32),
        ("edwards lifesciences", 2012, 328.19),
        ("edwards lifesciences", 2013, 239.34),
        # S&P 500 (distractor but realistic data)
        ("s&p 500", 2009, 126.46),
        ("s&p 500", 2010, 145.51),
        ("s&p 500", 2011, 148.59),
        ("s&p 500", 2012, 172.37),
        ("s&p 500", 2013, 228.19),
        # S&P 500 Healthcare Equipment (another distractor)
        ("s&p 500 healthcare equipment index", 2009, 120.83),
        ("s&p 500 healthcare equipment index", 2010, 117.02),
        ("s&p 500 healthcare equipment index", 2011, 123.37),
        ("s&p 500 healthcare equipment index", 2012, 145.84),
        ("s&p 500 healthcare equipment index", 2013, 186.00),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO cumulative_returns (company, year, return) VALUES (?,?,?);",
        data,
    )
    conn.commit()


def generate_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite database file")
    args = parser.parse_args()

    db_file = Path(args.output)
    if db_file.exists():
        db_file.unlink()  # Start from scratch each time for determinism

    generate_database(db_file)
    print(f"Synthetic database created at {db_file.resolve()}")


if __name__ == "__main__":
    main()
