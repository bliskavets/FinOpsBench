import argparse
import sqlite3
import os

"""
This generator builds the minimal synthetic SQLite database required to
answer the question about the cash-flow impact of the change in Entergy
Arkansas’s money-pool balance between 2015 and 2016.

Schema
------
Table: money_pool_balances
    year INTEGER PRIMARY KEY  -- fiscal year (December 31 balance)
    balance_thousands INTEGER -- receivable (+) or payable (−) amount in thousands

Only the balances that matter for the question (2013-2016) are inserted, but
an agent will only need 2015 and 2016.
"""

def create_db(db_path: str):
    # Remove an existing file so that rerunning the generator produces the same result.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the single required table
    cur.execute(
        """
        CREATE TABLE money_pool_balances(
            year INTEGER PRIMARY KEY,
            balance_thousands INTEGER
        );
        """
    )

    # Insert the synthetic data derived from the scenario description
    data = [
        (2013, 17531),    # receivable
        (2014, 2218),     # receivable
        (2015, -52742),   # payable (parentheses in disclosure)
        (2016, -51232)    # payable
    ]
    cur.executemany("INSERT INTO money_pool_balances(year, balance_thousands) VALUES (?, ?);", data)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB to generate")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
