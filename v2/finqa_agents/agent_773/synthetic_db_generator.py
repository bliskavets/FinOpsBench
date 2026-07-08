import argparse
import sqlite3
import os

"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains exactly the data points that are
necessary to compute the answer for the scenario described in the prompt:

We store the cumulative total return for each index / company for each year
(2010–2014).  For the base environment we only need a single table.
"""

def build_database(db_path: str):
    # Remove existing DB if present to ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            return_value REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Data insertion – values mirror the markdown table in the prompt
    # ------------------------------------------------------------------
    data_rows = [
        ("Edwards Lifesciences", 2010, 186.16),
        ("Edwards Lifesciences", 2011, 162.81),
        ("Edwards Lifesciences", 2012, 207.65),
        ("Edwards Lifesciences", 2013, 151.43),
        ("Edwards Lifesciences", 2014, 293.33),
        ("S&P 500", 2010, 115.06),
        ("S&P 500", 2011, 117.49),
        ("S&P 500", 2012, 136.30),
        ("S&P 500", 2013, 180.44),
        ("S&P 500", 2014, 205.14),
        ("S&P 500 Healthcare Equipment Index", 2010, 96.84),
        ("S&P 500 Healthcare Equipment Index", 2011, 102.07),
        ("S&P 500 Healthcare Equipment Index", 2012, 120.66),
        ("S&P 500 Healthcare Equipment Index", 2013, 153.85),
        ("S&P 500 Healthcare Equipment Index", 2014, 194.33),
    ]

    cur.executemany(
        "INSERT INTO cumulative_returns (entity_name, year, return_value) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()