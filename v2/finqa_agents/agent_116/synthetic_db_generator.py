import argparse, sqlite3, os, datetime

"""
Synthetic Database Generator
---------------------------
This script builds a very small SQLite database that mimics the investment
return table found in the scenario.  Only the data required to answer the
question *"what is the lowest return for the first year of investment?"* is
stored, but we still keep all six yearly checkpoints so that more complex
multi-hop reasoning can be constructed later on.

Schema
======
Table: investment_values
    id INTEGER PRIMARY KEY AUTOINCREMENT
    entity TEXT                -- e.g. "hum", "s&p 500", "peer group"
    valuation_date TEXT        -- ISO formatted date string, e.g. "2013-12-31"
    value REAL                 -- numeric value in dollars

No foreign keys are required for this minimal setup.
"""

def create_connection(db_path: str):
    # ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    return sqlite3.connect(db_path)

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investment_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            valuation_date TEXT NOT NULL,
            value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    data = {
        "hum": [100, 140, 176, 202, 247, 287],
        "s&p 500": [100, 114, 115, 129, 157, 150],
        "peer group": [100, 128, 135, 137, 173, 191],
    }
    dates = [
        "2013-12-31",
        "2014-12-31",
        "2015-12-31",
        "2016-12-31",
        "2017-12-31",
        "2018-12-31",
    ]

    cur = conn.cursor()
    for entity, values in data.items():
        for date, val in zip(dates, values):
            cur.execute(
                "INSERT INTO investment_values (entity, valuation_date, value) VALUES (?, ?, ?);",
                (entity, date, val),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Create synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database file to create.")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()