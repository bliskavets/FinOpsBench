import argparse
import os
import sqlite3


def create_db(db_path: str):
    """Create a minimal SQLite database containing financial statement data
    needed to answer the effective tax-rate question for 2013.
    """

    # Remove existing file to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table stores the metrics we need for each fiscal year
    cur.execute(
        """
        CREATE TABLE income_statement (
            year INTEGER PRIMARY KEY,
            net_income REAL NOT NULL,             -- Net income (loss) in millions
            income_tax_expense REAL NOT NULL      -- Income tax expense (benefit) in millions
        );
        """
    )

    # Populate the table with the data points extracted from the scenario
    rows = [
        (2013, 132.8, 62.7),
        # The following rows are optional for the base environment but will be
        # useful when we augment the database later.
        (2012, 119.0, 67.1),
        (2011, 17.1, 11.2),
        (2010, -29.2, -7.8),
        (2009, -373.4, -87.8),
    ]
    cur.executemany("INSERT INTO income_statement VALUES (?,?,?);", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where SQLite DB will be stored.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
