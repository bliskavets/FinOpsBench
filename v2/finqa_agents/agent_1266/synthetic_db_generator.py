import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# Synthetic Database Generator (INITIAL VERSION)
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains exactly the
# information needed to answer the question:
#   "In 2016 what percentage of total future minimum commitments ... is
#    represented by lease obligations?"
#
# Two tables are created:
#   1. lease_obligations  - annual lease-obligation amounts (in millions)
#   2. total_commitments  - annual totals of future minimum commitments (in
#                           millions).  These totals include lease obligations
#                           plus purchase obligations and any other relevant
#                           items.
#
# Only the rows relevant to the question (2015-2019 + thereafter) are inserted
# because that is sufficient to compute the requested percentage for 2016.
# -----------------------------------------------------------------------------

def build_db(db_path: str):
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_obligations (
            year TEXT PRIMARY KEY,
            amount_millions REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS total_commitments (
            year TEXT PRIMARY KEY,
            amount_millions REAL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate tables with the values extracted from the disclosure
    # ------------------------------------------------------------------
    lease_data = {
        "2015": 142,
        "2016": 106,
        "2017": 84,
        "2018": 63,
        "2019": 45,
        "thereafter": 91,
    }

    total_data = {
        "2015": 3408,
        "2016": 867,
        "2017": 667,
        "2018": 526,
        "2019": 467,
        "thereafter": 1781,
    }

    cur.executemany(
        "INSERT OR REPLACE INTO lease_obligations(year, amount_millions) VALUES (?, ?);",
        lease_data.items(),
    )

    cur.executemany(
        "INSERT OR REPLACE INTO total_commitments(year, amount_millions) VALUES (?, ?);",
        total_data.items(),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()