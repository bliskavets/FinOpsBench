import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script creates a very small SQLite database that holds the minimum amount of
information required to answer the question:
    "What was the average aeronautics 2019 operating profit from 2013 to 2015?"

Schema (v1 – non-augmented):
    aeronautics_financials
        year                INTEGER PRIMARY KEY
        net_sales           REAL        -- millions USD
        operating_profit    REAL        -- millions USD
        operating_margin    REAL        -- percentage, stored as decimal (e.g. 0.108 for 10.8%)
        backlog             REAL        -- millions USD

Only the three rows for 2013, 2014 and 2015 are inserted.  Values are taken from
the table embedded in the scenario description.  We *only* include what is
necessary for step 2 – more noise gets added in the augmented version.
"""

FINANCIAL_ROWS = [
    # year, net_sales, operating_profit, operating_margin, backlog
    (2013, 14123, 1612, 0.114, 28000),
    (2014, 14920, 1649, 0.111, 27600),
    (2015, 15570, 1681, 0.108, 31800),
]

def create_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # create fresh each time for reproducibility

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE aeronautics_financials (
            year INTEGER PRIMARY KEY,
            net_sales REAL,
            operating_profit REAL,
            operating_margin REAL,
            backlog REAL
        )
        """
    )

    # Insert seed data
    cur.executemany(
        "INSERT INTO aeronautics_financials VALUES (?,?,?,?,?)",
        FINANCIAL_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    create_db(db_path)


if __name__ == "__main__":
    main()
