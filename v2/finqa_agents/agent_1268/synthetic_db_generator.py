import argparse
import sqlite3
import os

"""
Synthetic Database Generator (initial version)
---------------------------------------------
Creates a minimal SQLite database that stores the carrying amounts of the
company's minority cost-method equity investments in non-publicly traded
securities for the two fiscal years mentioned in the scenario (2008 and 2009).
Only the information that is strictly necessary to compute the requested net
change is inserted.  We deliberately keep the schema small for this first
iteration – complexity will be added in the augmented version.

Schema
======
Table: equity_investments_non_public
    year                INTEGER  PRIMARY KEY
    amount_thousands    INTEGER  -- carrying amount expressed in thousands USD

The values correspond to the "$ 7,585" (for 2009) and "$ 9,278" (for 2008)
figures presented in the scenario.
"""

def generate_db(db_path: str):
    # If a stale database exists, remove it first to ensure reproducibility
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE equity_investments_non_public (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER
        );
        """
    )

    # Insert the two relevant rows (values are expressed in thousands USD)
    data = [
        (2008, 9278),  # September 27, 2008 carrying amount
        (2009, 7585)   # September 26, 2009 carrying amount
    ]
    cur.executemany("INSERT INTO equity_investments_non_public VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for initial environment")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB to create")
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
