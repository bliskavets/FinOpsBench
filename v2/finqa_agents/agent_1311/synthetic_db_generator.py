import argparse
import sqlite3
import os

"""
This script creates a synthetic SQLite database that contains the **minimal**
information needed to answer the question:
    "depreciation was up how much in total for 2013 and 2012?"

The database models yearly percentage increases in depreciation.  For the
current task we only need two facts extracted from the scenario:

1. Depreciation was up 7 % in 2014 compared to 2013.
2. Depreciation was up 1 % in 2013 compared to 2012.

The sum of these two percentages (7 % + 1 %) gives the answer 8 %.

Schema
------
Table: depreciation_changes
    year                INTEGER  -- the fiscal year whose depreciation change is described
    compare_to_year     INTEGER  -- the base year used for the comparison
    percent_increase    INTEGER  -- the % increase, stored as an integer ("7" for 7 %)

Only the rows strictly necessary for the computation are inserted.  Additional
rows will be added later in the augmented version of the environment.
"""

def create_database(db_path: str):
    # Remove the existing DB if it exists so that repeated runs produce the same result
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE depreciation_changes (
            year INTEGER NOT NULL,
            compare_to_year INTEGER NOT NULL,
            percent_increase INTEGER NOT NULL,
            PRIMARY KEY (year, compare_to_year)
        );
        """
    )

    # Insert the two key facts extracted from the narrative
    data = [
        # (year, compare_to_year, percent_increase)
        (2014, 2013, 7),   # "depreciation was up 7% compared to 2013"
        (2013, 2012, 1),   # "depreciation was up 1% in 2013 compared to 2012"
    ]

    cur.executemany(
        "INSERT INTO depreciation_changes (year, compare_to_year, percent_increase) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()