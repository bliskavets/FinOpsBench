import argparse
import sqlite3
import os

# --------------------------------------------------------------------------------------
# Synthetic database generator (simple version)
# --------------------------------------------------------------------------------------
# This script creates the minimal database that is required to answer the question:
# "what is the increase observed in the weighted average grant date fair value of the
#  restricted stocks in 2006 and 2007?"
#
# We only need one table with the weighted-average grant-date fair values for the two
# years in question (and we also insert 2005 for completeness).
# --------------------------------------------------------------------------------------

def generate_db(db_path: str):
    # Remove existing DB if any to get a clean run each time
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table.
    cur.execute(
        """
        CREATE TABLE restricted_stock_fair_value (
            year INTEGER PRIMARY KEY,
            weighted_avg_grant_date_fair_value REAL
        )
        """
    )

    # Insert the required rows (numbers taken from the scenario description).
    data = [
        (2005, 32.81),
        (2006, 54.36),
        (2007, 63.59),
    ]
    cur.executemany(
        "INSERT INTO restricted_stock_fair_value (year, weighted_avg_grant_date_fair_value) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for restricted stock example.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
