import argparse
import sqlite3
from pathlib import Path

"""
This script generates a small SQLite data-base that contains just enough data to
answer the question:
    "Did the B series stock's 5-year performance beat the S&P 500?"

The minimal schema is purposely simple, yet it already separates entity
information (the stock itself) from the metric that is needed (cumulative total
return on specific dates).  This separation will later allow us to add more
tables and metrics in the *augmented* version, making the reasoning path
longer.

Schema
------
1. stocks
       stock_id     INTEGER  PRIMARY KEY
       ticker       TEXT     UNIQUE NOT NULL   -- e.g. "DISCB", "SP500"
       name         TEXT                     

2. cumulative_returns
       id           INTEGER  PRIMARY KEY
       stock_id     INTEGER  NOT NULL         -- references stocks(stock_id)
       date         TEXT     NOT NULL         -- ISO date string YYYY-MM-DD
       cumulative_return REAL NOT NULL        -- cumulative total return index

Only the two stocks directly relevant to the question are inserted, but the
schema is flexible enough to receive more data later.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Enable foreign keys just for good measure.
    cur.execute("PRAGMA foreign_keys = ON;")

    # Table: stocks
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stocks (
            stock_id     INTEGER PRIMARY KEY,
            ticker       TEXT UNIQUE NOT NULL,
            name         TEXT
        );
        """
    )

    # Table: cumulative_returns
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            id                INTEGER PRIMARY KEY,
            stock_id          INTEGER NOT NULL,
            date              TEXT    NOT NULL,
            cumulative_return REAL    NOT NULL,
            FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the two key stocks: Discovery Series B (ticker used "DISCB") and S&P 500 index.
    stocks = [
        ("DISCB", "Discovery Communications Series B Common Stock"),
        ("SP500", "Standard and Poor's 500 Index"),
    ]

    cur.executemany("INSERT OR IGNORE INTO stocks (ticker, name) VALUES (?, ?);", stocks)

    # Fetch the generated stock_ids so we can use them as foreign keys.
    cur.execute("SELECT stock_id, ticker FROM stocks;")
    id_map = {ticker: sid for sid, ticker in cur.fetchall()}

    # Cumulative total return data taken from the supplied table.
    # The values are expressed with 2013-12-31 = 100.
    data = {
        "DISCB": {
            "2013-12-31": 100.00,
            "2014-12-31": 80.56,
            "2015-12-31": 58.82,
            "2016-12-31": 63.44,
            "2017-12-31": 53.97,
            "2018-12-31": 72.90,
        },
        "SP500": {
            "2013-12-31": 100.00,
            "2014-12-31": 111.39,
            "2015-12-31": 110.58,
            "2016-12-31": 121.13,
            "2017-12-31": 144.65,
            "2018-12-31": 135.63,
        },
    }

    rows = []
    for ticker, series in data.items():
        stock_id = id_map[ticker]
        for date_str, value in series.items():
            rows.append((stock_id, date_str, value))

    cur.executemany(
        "INSERT INTO cumulative_returns (stock_id, date, cumulative_return) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
