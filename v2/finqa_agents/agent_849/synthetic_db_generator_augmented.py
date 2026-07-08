import argparse
import sqlite3
from pathlib import Path
import random

"""
Augmented synthetic database generator.

Compared with the *minimal* generator, this script introduces extra tables and
populates them with plenty of distracting data so that the reasoning path that
leads to the correct answer becomes longer and less obvious.

Schema (new tables marked with *)
---------------------------------
1.  stocks
        stock_id   INTEGER PRIMARY KEY
        ticker     TEXT UNIQUE NOT NULL
        name       TEXT

2.  cumulative_returns                      -- kept for backward-compatibility
        id          INTEGER PRIMARY KEY
        stock_id    INTEGER NOT NULL        -- FK → stocks(stock_id)
        date        TEXT    NOT NULL        -- ISO YYYY-MM-DD
        cumulative_return REAL NOT NULL

3*. yearly_total_returns                    -- agent must use this table
        id          INTEGER PRIMARY KEY
        stock_id    INTEGER NOT NULL        -- FK → stocks(stock_id)
        year        INTEGER NOT NULL
        total_return_factor REAL NOT NULL   -- (1 + total return expressed as factor)

4*. daily_prices                            -- noisy, NOT needed to solve task
        id          INTEGER PRIMARY KEY
        stock_id    INTEGER NOT NULL
        date        TEXT NOT NULL
        adj_close   REAL NOT NULL

The answer to the question “Did DISCB beat the S&P 500 over the five-year
period 2014-2018 inclusive?” can be derived by multiplying the yearly return
factors for each of the two tickers from the yearly_total_returns table and
comparing the resulting cumulative factors.

Additional tickers (noise) are inserted with random return factors so that the
agent has to locate the relevant securities programmatically.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    # Table: stocks
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stocks (
            stock_id INTEGER PRIMARY KEY,
            ticker   TEXT UNIQUE NOT NULL,
            name     TEXT
        );
        """
    )

    # Table: cumulative_returns (unchanged from base version)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            id                INTEGER PRIMARY KEY,
            stock_id          INTEGER NOT NULL,
            date              TEXT NOT NULL,
            cumulative_return REAL NOT NULL,
            FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
        );
        """
    )

    # NEW: yearly_total_returns
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_total_returns (
            id                   INTEGER PRIMARY KEY,
            stock_id             INTEGER NOT NULL,
            year                 INTEGER NOT NULL,
            total_return_factor  REAL NOT NULL,
            FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
        );
        """
    )

    # NEW: daily_prices (pure noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_prices (
            id         INTEGER PRIMARY KEY,
            stock_id   INTEGER NOT NULL,
            date       TEXT NOT NULL,
            adj_close  REAL NOT NULL,
            FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
        );
        """
    )

    conn.commit()


def _insert_stocks(cur):
    # Relevant tickers
    base_stocks = [
        ("DISCB", "Discovery Communications Series B Common Stock"),
        ("SP500", "Standard & Poor's 500 Index"),
    ]

    # Some distraction tickers with plausible names
    noise_tickers = [
        ("AAPL", "Apple Inc."),
        ("MSFT", "Microsoft Corporation"),
        ("GOOG", "Alphabet Inc. Class C"),
        ("NFLX", "Netflix, Inc."),
        ("AMZN", "Amazon.com, Inc."),
    ]

    cur.executemany("INSERT OR IGNORE INTO stocks (ticker, name) VALUES (?, ?);", base_stocks + noise_tickers)


# Original cumulative return indices (from 2013-12-31 baseline = 100)
_BASE_CUM_RET = {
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


# Helper to create random noisy yearly return factors (around ±25 %)
def _random_yearly_factor():
    return round(random.uniform(0.75, 1.25), 4)


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    _insert_stocks(cur)

    # Retrieve stock-id mapping
    cur.execute("SELECT stock_id, ticker FROM stocks;")
    id_map = {ticker: sid for sid, ticker in cur.fetchall()}

    # ------------------------------------------------------------------
    # 1) Populate cumulative_returns for DISCB & SP500 (only those two)
    # ------------------------------------------------------------------
    cum_rows = []
    for ticker, series in _BASE_CUM_RET.items():
        sid = id_map[ticker]
        for dt, val in series.items():
            cum_rows.append((sid, dt, val))
    cur.executemany(
        "INSERT INTO cumulative_returns (stock_id, date, cumulative_return) VALUES (?,?,?);",
        cum_rows,
    )

    # ------------------------------------------------------------------
    # 2) Derive yearly_total_returns for **all** tickers (real + noise)
    # ------------------------------------------------------------------
    ytr_rows = []

    # First the two relevant tickers based on real data
    for ticker, series in _BASE_CUM_RET.items():
        sid = id_map[ticker]
        years = sorted(series.keys())
        # compute factor year-by-year: YEAR_n / YEAR_{n-1}
        for prev, curr in zip(years[:-1], years[1:]):
            year = int(curr[:4])
            factor = round(series[curr] / series[prev], 6)
            ytr_rows.append((sid, year, factor))

    # Now produce totally random yearly returns 2014-2018 for noisy tickers
    noise_years = range(2014, 2019)
    noise_tickers = [t for t in id_map if t not in _BASE_CUM_RET]

    for ticker in noise_tickers:
        sid = id_map[ticker]
        for yr in noise_years:
            ytr_rows.append((sid, yr, _random_yearly_factor()))

    cur.executemany(
        "INSERT INTO yearly_total_returns (stock_id, year, total_return_factor) VALUES (?,?,?);",
        ytr_rows,
    )

    # ------------------------------------------------------------------
    # 3) Insert random daily prices (pure distraction)
    # ------------------------------------------------------------------
    daily_rows = []
    for ticker in id_map:
        sid = id_map[ticker]
        # random 10 dates across 2018 for each ticker
        for month in range(1, 11):
            date = f"2018-{month:02d}-15"
            price = round(random.uniform(50, 500), 2)
            daily_rows.append((sid, date, price))
    cur.executemany(
        "INSERT INTO daily_prices (stock_id, date, adj_close) VALUES (?,?,?);",
        daily_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
