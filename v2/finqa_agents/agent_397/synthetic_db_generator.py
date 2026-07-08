import argparse
import sqlite3
import os

"""
This script creates a minimal SQLite database that contains the
information necessary to answer the question:
    "What were average operating profit for aeronautics in millions from 2008 to 2010?"

Schema (very small on purpose for the initial version):
------------------------------------------------------
1. operating_metrics
   - year INTEGER
   - metric TEXT            -- e.g. 'operating_profit'
   - value_millions INTEGER -- numeric value already expressed in millions

Only three records are inserted – the operating profit of the Aeronautics
segment for 2008, 2009 and 2010.
"""

def build_database(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Start fresh every time the script is executed
        cur.execute("DROP TABLE IF EXISTS operating_metrics;")
        cur.execute(
            """
            CREATE TABLE operating_metrics (
                year INTEGER NOT NULL,
                metric TEXT NOT NULL,
                value_millions INTEGER NOT NULL,
                PRIMARY KEY (year, metric)
            );
            """
        )

        # Insert the three required rows (values taken from the provided scenario/table)
        data = [
            (2010, "operating_profit", 1502),
            (2009, "operating_profit", 1577),
            (2008, "operating_profit", 1433),
        ]
        cur.executemany(
            "INSERT INTO operating_metrics (year, metric, value_millions) VALUES (?, ?, ?);",
            data,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the Aeronautics operating profit dataset.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()