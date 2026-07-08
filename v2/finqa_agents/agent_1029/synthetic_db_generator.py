import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic database generator (basic version)
# ---------------------------------------------------------------------------
# This script builds the *minimal* schema needed to answer the current
# question: "what is the percent increase in rent expense from 2012 to 2013?"
#
# Only one table – rent_expenses – is required.  It stores the historical
# rent‐expense figures the narrative discloses.  Amounts are expressed in
# millions of U.S. dollars, matching the source disclosure.
# ---------------------------------------------------------------------------


def build_database(db_path: str):
    """Create an SQLite database containing the rent_expenses table.

    The table layout:
        rent_expenses(
            year INTEGER PRIMARY KEY,
            amount_million REAL   -- value in millions of USD
        )
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1️⃣  Create schema.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS rent_expenses (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )

    # 2️⃣  Populate table with the specific data extracted from the narrative.
    # Source sentence: "the company incurred total rent expense of $ 94 million ,
    # $ 89 million and $ 76 million in fiscal 2013 , 2012 and 2011 , respectively ."
    rows = [
        (2011, 76.0),
        (2012, 89.0),
        (2013, 94.0),
    ]

    cur.executemany("INSERT OR REPLACE INTO rent_expenses(year, amount_million) VALUES (?, ?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for rent expense scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database to create")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
