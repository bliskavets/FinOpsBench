import argparse
import sqlite3

# -------------------------------------------------------------
# Synthetic Database Generator (Step 2)
# -------------------------------------------------------------
# This script creates a very small SQLite database that contains
# just enough information to answer this particular question:
#     "What is the net change in the balance of allowance for
#      doubtful accounts during 2016?"
#
# Schema (minimal version)
# -----------------------
# allowance_balances
#     year               INTEGER  PRIMARY KEY
#     beginning_balance  INTEGER  -- in millions
#     ending_balance     INTEGER  -- in millions
#
# For the year 2016 we insert:
#   beginning_balance = 75 (in millions)
#   ending_balance    = 68 (in millions)
# The net change (ending – beginning) is therefore -7.
#
# We also insert the 2015 and 2014 rows so that the table looks
# more realistic, although they are not strictly required to
# answer the target question.
# -------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allowance_balances (
            year               INTEGER PRIMARY KEY,
            beginning_balance  INTEGER NOT NULL,  -- amounts in millions
            ending_balance     INTEGER NOT NULL   -- amounts in millions
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    sample_rows = [
        # year, beginning, ending
        (2016, 75, 68),
        (2015, 77, 75),
        (2014, 81, 77),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO allowance_balances (year, beginning_balance, ending_balance) VALUES (?,?,?)"
        " ON CONFLICT(year) DO UPDATE SET beginning_balance = excluded.beginning_balance, ending_balance = excluded.ending_balance;",
        sample_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB for the allowance-for-doubtful-accounts scenario"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
