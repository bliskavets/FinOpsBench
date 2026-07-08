import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
-------------------------
Creates a lightweight SQLite database that contains the minimum amount of
information required to answer the question:

  "For the years ended December 31, 2006 and 2005 what was the average
   weighted-average exercise price for options outstanding?"

The relevant values (taken from the scenario text) are the weighted-average
exercise prices for options outstanding at 12/31/2006 and 12/31/2005, i.e.:

* 2006 → 58.38
* 2005 → 56.58

These two numbers are stored in the table `options_data` together with some
additional (non-essential) data so that a future agent must perform a lookup
and an aggregation instead of receiving the answer directly.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A very small realistic schema that can later be expanded.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS options_data (
            year INTEGER PRIMARY KEY,
            exercisable_shares INTEGER,          -- number of shares exercisable at year-end
            weighted_avg_price REAL             -- weighted-average exercise price ($)
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    """Insert a couple of rows, including decoy data for 2007 to make it less trivial."""
    rows = [
        (2005, 13_582_000, 56.58),
        (2006, 10_743_000, 58.38),
        # 2007 row is not required for the answer but helps avoid hard-coding.
        (2007, 10_496_000, 59.95),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO options_data (year, exercisable_shares, weighted_avg_price) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB with option data.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(output_path))
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()