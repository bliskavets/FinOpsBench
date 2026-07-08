import argparse
import sqlite3

"""
Synthetic Database Generator (initial version)
=============================================
This script builds the **minimal** SQLite schema required to answer the
question:
    "Assuming that all the balance of cash and cash equivalents and
     marketable securities is invested to generate the given interest
     income, what would be the average return of these investments in
     2013?"

To compute the average return the following two facts are needed:
  1. Year-end balance of cash, cash equivalents and marketable
     securities for 2013 (denominator).
  2. Interest income earned during 2013 from investing that balance
     (numerator).

The database therefore contains a single table `cash_investments` with
columns:
    - year INTEGER PRIMARY KEY
    - balance REAL      -- Balance at 31-Dec of the year (in millions)
    - interest_income REAL  -- Interest income for that year (in millions)

Only the figures relevant to the task (year 2013) are inserted.  Units
(millions of USD) mirror those in the scenario description, so the
ratio `interest_income / balance` directly yields the annual return in
decimal form.
"""

def build_db(db_path: str) -> None:
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_investments (
            year INTEGER PRIMARY KEY,
            balance REAL NOT NULL,
            interest_income REAL NOT NULL
        )
        """
    )

    # Insert the single required row (values drawn from scenario)
    cur.execute(
        """
        INSERT OR REPLACE INTO cash_investments (year, balance, interest_income)
        VALUES (2013, 1642.1, 24.7)
        """
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
