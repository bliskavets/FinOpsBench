import argparse
import sqlite3
from pathlib import Path

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Single table sufficient to store roll-forward balances
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS valuation_allowance_rollforward (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            balance_type TEXT CHECK(balance_type IN ('beginning','ending','expense')) NOT NULL,
            amount_usd_thousands INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_sample_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Data for 2017 which is necessary to answer the question
    data_rows = [
        (2017, 'beginning', 96838),
        (2017, 'ending',    127283),
        # Additional data to make DB look more realistic (not strictly necessary for the basic task)
        (2017, 'expense',   30445),
        (2016, 'beginning', 98966),
        (2016, 'ending',    96838),
        (2016, 'expense',  -2128),
        (2015, 'beginning', 85207),
        (2015, 'ending',    98966)
    ]
    cur.executemany(
        "INSERT INTO valuation_allowance_rollforward (fiscal_year, balance_type, amount_usd_thousands) VALUES (?,?,?)",
        data_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for valuation allowance roll-forward example")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_sample_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
