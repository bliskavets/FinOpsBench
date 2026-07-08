import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator for the finance scenario.

This script creates a small SQLite database that stores annual revenue
information broken down by the contribution from Variable-Interest
Entities (VIEs) and the firm’s total revenue.  Only the information
necessary to answer the question "in 2003 what was the percent of the
total revenues from vies" is inserted, but additional decoy years are
added so that the data set is not trivially simple.
"""

DATA = [
    # year, vie_revenue (in millions), total_revenue (in millions)
    (2000, 55.0, 990.0),
    (2001, 61.0, 1_002.0),
    (2002, 70.0, 1_050.0),
    # Ground-truth row corresponding to the scenario text
    (2003, 79.0, 1_058.0),
    # Additional years to add noise
    (2004, 83.0, 1_115.0),
    (2005, 90.0, 1_200.0),
]

def build_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing table if the script is rerun
    cur.execute("DROP TABLE IF EXISTS revenue_by_year")
    cur.execute(
        """
        CREATE TABLE revenue_by_year (
            year INTEGER PRIMARY KEY,
            vie_revenue REAL NOT NULL,   -- in millions
            total_revenue REAL NOT NULL  -- in millions
        )
        """
    )

    cur.executemany(
        "INSERT INTO revenue_by_year (year, vie_revenue, total_revenue) VALUES (?, ?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
