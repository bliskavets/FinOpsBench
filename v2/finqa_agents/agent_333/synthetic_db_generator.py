import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic database generator (basic version)
# ---------------------------------------------------------------------------
# This script creates a small SQLite database that contains exactly the
# information required to answer the question:
#   "As of December 31, 2016 what was the percent of the total future minimum
#    lease commitments for operating leases that was due in 2017?"
#
# We only need two numeric facts:
#   1. The 2017 operating-lease commitment amount (42)
#   2. The total of all future operating-lease commitments (163)
#
# Instead of storing the total directly, we store the individual period values
# and let downstream tooling compute the total via SQL SUM().
#
# Table: operating_lease_commitments
#   period  TEXT  PRIMARY KEY   -- e.g. "2017", "2018", ..., "thereafter"
#   amount  REAL               -- commitment amount in millions USD
# ---------------------------------------------------------------------------

def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_lease_commitments (
            period  TEXT PRIMARY KEY,
            amount  REAL NOT NULL
        );
        """
    )

    # Insert the data extracted from the disclosure
    data = [
        ("2017", 42.0),
        ("2018", 35.0),
        ("2019", 28.0),
        ("2020", 20.0),
        ("2021", 10.0),
        ("thereafter", 28.0),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO operating_lease_commitments (period, amount) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
