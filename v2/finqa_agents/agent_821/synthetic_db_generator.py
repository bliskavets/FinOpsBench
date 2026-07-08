import argparse
import sqlite3
import os

"""
This script builds a minimal synthetic SQLite database that models the small excerpt of
option-pricing / compensation information described in the scenario.
Only the columns that are strictly necessary for answering the sample question are
created.  The question asks for the average of the “income tax benefit realized”
metric across three years (2016-2018).  Consequently, each row stores the metric
value for a single calendar year as well as a few additional fields that exist in
the original table (they are not used yet but will be handy for later augmentation).
"""


DATA = [
    # year, intrinsic_value, exercise_proceeds, income_tax_benefit_realized
    (2016, 18.0, 15.0, 6.0),
    (2017, 10.0, 11.0, 3.0),
    (2018, 9.0, 7.0, 2.0),
]


def build_db(path: str):
    # Remove existing file to start from a clean slate
    if os.path.isfile(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # A single table that keeps the grant-related metrics per year.
    cur.execute(
        """
        CREATE TABLE option_pricing_grants (
            year INTEGER PRIMARY KEY,
            intrinsic_value REAL,
            exercise_proceeds REAL,
            income_tax_benefit_realized REAL
        );
        """
    )

    # Populate with the synthetic numbers reproduced from the scenario
    cur.executemany(
        """
        INSERT INTO option_pricing_grants
            (year, intrinsic_value, exercise_proceeds, income_tax_benefit_realized)
        VALUES (?, ?, ?, ?);
        """,
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
