import argparse
import sqlite3

# --------------------------------------------------------------
# Synthetic Database Generator (baseline version)
# --------------------------------------------------------------
# This script creates a minimal SQLite database that contains all
# of the information required to answer the question:
#   "By how much did the company's valuation allowance change
#    from 2012 to 2013 (percentage)?"
#
# The core information we need is the year-end valuation allowance
# balances for 2012 and 2013.  These values are stored in the
# table `valuation_allowance` created below.
# --------------------------------------------------------------

def build_database(db_path: str):
    """Create the SQLite DB and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow re-runs of the script.
    cur.execute("DROP TABLE IF EXISTS valuation_allowance;")

    # Core table: stores year-end valuation allowance balances (in USD 000s).
    cur.execute(
        """
        CREATE TABLE valuation_allowance (
            year INTEGER PRIMARY KEY,
            balance INTEGER  -- stored without the leading dollar sign / commas
        );
        """
    )

    # Insert only the rows that are required to compute the answer.
    # Values taken from the scenario table in the prompt.
    data = [
        (2011, 21579),   # 31-Dec-2011 balance
        (2012, 19520),   # 31-Dec-2012 balance
        (2013, 13555),   # 31-Dec-2013 balance
    ]
    cur.executemany("INSERT INTO valuation_allowance (year, balance) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for baseline environment")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file to create")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()