import argparse
import sqlite3

# ----------------------------------------------------------------------------
# synthetic_db_generator.py
# ----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains exactly the
# information required to answer the question:
#   "interest and dividend income was what percent of total other income in 2010?"
#
# The database consists of a single table `other_income` with the following
# schema:
#   year INTEGER PRIMARY KEY
#   interest_dividend_income REAL   -- value in millions USD
#   total_other_income_expense REAL -- value in millions USD
#
# Three rows (2009-2011) are inserted so that the agent can retrieve the
# 2010 figures and compute the requested percentage.
# ----------------------------------------------------------------------------

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script is idempotent.
    cur.execute("DROP TABLE IF EXISTS other_income;")

    # Create the table.
    cur.execute(
        """
        CREATE TABLE other_income (
            year INTEGER PRIMARY KEY,
            interest_dividend_income REAL,
            total_other_income_expense REAL
        );
        """
    )

    # Insert the synthetic records.  Numbers are taken from the scenario.
    rows = [
        (2009, 407.0, 326.0),  # year, interest/dividend, total other income
        (2010, 311.0, 155.0),
        (2011, 519.0, 415.0),
    ]
    cur.executemany(
        "INSERT INTO other_income (year, interest_dividend_income, total_other_income_expense) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
