import argparse
import sqlite3

"""
This script creates a minimal synthetic SQLite database that is sufficient to
answer the question:

    "was the weighted-average risk-free rate greater than the dividend yield?"

Schema (very small on purpose for the initial version):

Table: assumptions
    id                INTEGER PRIMARY KEY AUTOINCREMENT
    name              TEXT UNIQUE          -- metric / assumption name
    value_percentage  REAL                 -- numeric value expressed as a percentage (e.g. 1.58 for 1.58%)

Only the rows strictly needed for the comparison are inserted, plus a couple of
un-needed decoys to demonstrate that not every row is relevant.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create the table ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS assumptions (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            name             TEXT UNIQUE,
            value_percentage REAL
        );
        """
    )

    # 2. Populate it with the key data -------------------------------------
    rows = [
        ("weighted_average_risk_free_rate", 1.58),  # 1.58 %
        ("dividend_yield",                   1.00),  # 1.00 %

        # Some extra rows that are *not* directly needed for the answer
        ("weighted_average_volatility",     35.00),  # distracting, in %
        ("weighted_average_grant_date_fair_value", 4.75),
    ]

    cur.executemany(
        """INSERT OR REPLACE INTO assumptions (name, value_percentage)
               VALUES (?, ?);""",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for the QA task.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic DB created at {args.output}")


if __name__ == "__main__":
    main()
