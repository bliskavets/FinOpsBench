import argparse
import sqlite3
from pathlib import Path

# Synthetic DB generator for the initial (simple) environment.
# It creates exactly the minimal amount of structured data that is
# necessary to answer the question: "what is the growth rate in operating
# profit for aeronautics in 2014?"  
#
# Database: synthetic_finance.db  
# Table: segment_financials
#   segment           TEXT  (e.g., 'Aeronautics')
#   year              INTEGER (e.g., 2014)
#   net_sales         REAL    (millions USD)
#   operating_profit  REAL    (millions USD)
#   operating_margin  REAL    (percentage as a float, e.g., 11.1 for 11.1%)
#   backlog           REAL    (millions USD)
#
# Only the rows strictly required for the task are inserted (Aeronautics
# for years 2012-2014).  The values replicate those shown in the original
# markdown table and surrounding narrative.

DATA_ROWS = [
    (
        "Aeronautics", 2014, 14920.0, 1649.0, 11.1, 27600.0,
    ),
    (
        "Aeronautics", 2013, 14123.0, 1612.0, 11.4, 28000.0,
    ),
    (
        "Aeronautics", 2012, 14953.0, 1699.0, 11.4, 30100.0,
    ),
]


def create_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # ensure a clean build each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the single required table
    cur.execute(
        """
        CREATE TABLE segment_financials (
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            net_sales REAL,
            operating_profit REAL,
            operating_margin REAL,
            backlog REAL,
            PRIMARY KEY (segment, year)
        );
        """
    )

    # Insert the minimal data rows
    cur.executemany(
        """
        INSERT INTO segment_financials (
            segment, year, net_sales, operating_profit, operating_margin, backlog
        ) VALUES (?, ?, ?, ?, ?, ?)""",
        DATA_ROWS,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the Aeronautics growth-rate task")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_database(Path(args.output))
