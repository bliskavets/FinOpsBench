import argparse
import sqlite3
import os

"""
This script creates a very small sqlite database that is **just sufficient** to
compute the growth in the risk-free interest rate from 2004 to 2005.

Schema
------
RiskFreeRates
    year  INTEGER  PRIMARY KEY
    rate  REAL     -- percentage value, e.g. 4.19 for 4.19%

We only insert the three years that appear in the original disclosure so that
additional years can be added later when we build the augmented environment.
"""

def build_database(path: str):
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if the script is re-run.
    cur.execute("DROP TABLE IF EXISTS RiskFreeRates")

    cur.execute(
        """
        CREATE TABLE RiskFreeRates(
            year  INTEGER PRIMARY KEY,
            rate  REAL NOT NULL
        )
        """
    )

    # Insert the values exactly as they appear in the disclosure.
    data = [
        (2004, 3.02),
        (2005, 4.19),
        (2006, 4.60),  # not strictly needed for the answer but keeps the table realistic
    ]
    cur.executemany("INSERT INTO RiskFreeRates(year, rate) VALUES (?, ?)", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be saved.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()