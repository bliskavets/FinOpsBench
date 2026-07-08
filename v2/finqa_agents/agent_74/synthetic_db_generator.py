import argparse
import sqlite3

# Synthetic database generator for the financial scenario.
# It stores the receivables / (payables) to the money pool that are
# needed to answer the question about the percent change from 2001 to 2002.


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # One simple table is enough for this step – it holds the yearly values
    # (in thousands of dollars) of receivables / payables to the money pool.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS money_pool_receivables (
            year INTEGER PRIMARY KEY,
            amount_thousands REAL  -- signed value, negative means payable (bracketed number)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert the four years that appear in the scenario.
    # Values are taken from the scenario's markdown table (amounts in thousands):
    # 2004:  $ 40,549  ->  40549
    # 2003: ( $ 41,317 ) -> -41317
    # 2002:  $ 18,854  ->  18854
    # 2001:  $ 3,812   ->   3812
    data = [
        (2004, 40549),
        (2003, -41317),
        (2002, 18854),
        (2001, 3812),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO money_pool_receivables (year, amount_thousands) VALUES (?, ?);",
        data,
    )
    conn.commit()


def build_database(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
