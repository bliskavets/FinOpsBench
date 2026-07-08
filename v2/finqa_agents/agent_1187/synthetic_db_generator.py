import argparse
import sqlite3
import os

DEFAULT_DB_PATH = "synthetic_finance.db"

# The minimal synthetic database captures the portion of the markdown table that is
# actually required to compute the answer: the pro-forma values for Assets and
# Liabilities.  We place them in a table called `financial_statement` with the
# following schema:
#   metric        TEXT PRIMARY KEY         ("assets", "liabilities", ...)
#   reported      REAL                     (reported column from the table)
#   pro_forma     REAL                     (pro-forma column from the table)
#
# Only the two rows we need are inserted, but the schema allows easy expansion
# during the augmented-environment phase.

def create_db(db_path: str = DEFAULT_DB_PATH):
    # Remove existing DB so that reruns start cleanly.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create the table.
    cur.execute(
        """
        CREATE TABLE financial_statement (
            metric TEXT PRIMARY KEY,
            reported REAL,
            pro_forma REAL
        );
        """
    )

    # 2. Populate it with the two relevant rows from the scenario.
    data = [
        ("assets",      1562.1, 1623.9),  # values are in billions
        ("liabilities", 1438.9, 1500.9)
    ]
    cur.executemany(
        "INSERT INTO financial_statement (metric, reported, pro_forma) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path to the SQLite database that will be generated.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()