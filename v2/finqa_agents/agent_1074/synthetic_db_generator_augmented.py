import argparse
import sqlite3
import os
import random
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py

Creates a richer, more realistic SQLite database that models various
financial facts for the company across multiple years.  Besides the core
information (dividend-yield assumption for 2010 and the year-end stock
price of $22.97) the database also contains plenty of additional (but
irrelevant) data to increase the search-space for an agentic model.

Schema
------
    years
        year INTEGER PRIMARY KEY
        notes TEXT

    option_assumptions
        year INTEGER  -- 4-digit year (FK -> years.year)
        metric_name TEXT   -- e.g. "dividend_yield", "volatility"
        value REAL         -- numeric value (percentage points for yields)
        PRIMARY KEY (year, metric_name)

    stock_prices
        trade_date TEXT    -- ISO yyyy-mm-dd; PRIMARY KEY
        closing_price REAL -- $/share at close
        volume INTEGER     -- daily volume (irrelevant to the task)

    holidays
        holiday_date TEXT PRIMARY KEY
        description TEXT

NOTE: All tables other than *option_assumptions* and *stock_prices*
      exist purely to add noise / extra join paths.
"""

def make_connection(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    return sqlite3.connect(path)

# ---------------------------------------------------------------------------
# DDL
# ---------------------------------------------------------------------------

def initialise_schema(con: sqlite3.Connection):
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS years (
            year  INTEGER PRIMARY KEY,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS option_assumptions (
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric_name),
            FOREIGN KEY (year) REFERENCES years(year)
        );

        CREATE TABLE IF NOT EXISTS stock_prices (
            trade_date TEXT PRIMARY KEY,
            closing_price REAL NOT NULL,
            volume INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS holidays (
            holiday_date TEXT PRIMARY KEY,
            description TEXT NOT NULL
        );
        """
    )
    con.commit()

# ---------------------------------------------------------------------------
# Helpers for synthetic data
# ---------------------------------------------------------------------------

_RANDOM = random.Random(830119)  # deterministic seed for reproducibility


def _daterange(start: date, end: date):
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=1)


def _is_weekday(d: date):
    return d.weekday() < 5  # 0-Mon, 4-Fri

# ---------------------------------------------------------------------------
# Populate DATA
# ---------------------------------------------------------------------------

OPTION_RAW_DATA = {
    2010: {
        "risk_free_interest_rate": 1.1,
        "volatility": 35.6,
        "dividend_yield": 0.7,
        "weighted_average_expected_life": 4.4,
    },
    2009: {
        "risk_free_interest_rate": 2.3,
        "volatility": 35.0,
        "dividend_yield": 1.0,
        "weighted_average_expected_life": 5.0,
    },
    2008: {
        "risk_free_interest_rate": 2.8,
        "volatility": 26.0,
        "dividend_yield": 1.0,
        "weighted_average_expected_life": 5.3,
    },
    # add some noise years
    2011: {
        "risk_free_interest_rate": 0.8,
        "volatility": 33.2,
        "dividend_yield": 0.6,
        "weighted_average_expected_life": 4.6,
    },
    2007: {
        "risk_free_interest_rate": 3.1,
        "volatility": 29.8,
        "dividend_yield": 0.9,
        "weighted_average_expected_life": 5.5,
    },
}

# Pre-defined 31-Dec closing prices for a few years (ground-truth for 2010)
YEAR_END_PRICES = {
    2010: 22.97,  # <- critical fact
    2009: 24.12,
    2008: 18.35,
    2011: 27.45,
    2007: 31.02,
}


def populate_years(con: sqlite3.Connection):
    cur = con.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO years(year, notes) VALUES (?, ?)",
        [(yr, "auto-generated") for yr in OPTION_RAW_DATA.keys()],
    )
    con.commit()


def populate_option_assumptions(con: sqlite3.Connection):
    cur = con.cursor()
    rows = [
        (year, metric, value)
        for year, metrics in OPTION_RAW_DATA.items()
        for metric, value in metrics.items()
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO option_assumptions(year, metric_name, value) VALUES (?,?,?)",
        rows,
    )
    con.commit()


def populate_stock_prices(con: sqlite3.Connection):
    """Populate synthetic daily prices for 2007-2011 inclusive.

    Actual year-end close values for certain years come from YEAR_END_PRICES
    to anchor the dataset; all other days are random walks around them.
    """

    cur = con.cursor()

    for yr in range(2007, 2012):
        start = date(yr, 1, 2)  # first trading day usually Jan-2
        end = date(yr, 12, 31)

        # base price (choose year-end price if exists, else random 20-40)
        base_price = YEAR_END_PRICES.get(yr, _RANDOM.uniform(20.0, 40.0))

        price = base_price * _RANDOM.uniform(0.9, 1.1)  # start offset

        for d in _daterange(start, end):
            if not _is_weekday(d):
                continue  # skip weekends

            # simple random walk
            daily_change = _RANDOM.uniform(-0.02, 0.02)  # ±2%
            price = max(5.0, price * (1 + daily_change))

            # override 31-Dec with canonical closing price if defined
            if d.month == 12 and d.day == 31 and yr in YEAR_END_PRICES:
                price = YEAR_END_PRICES[yr]

            volume = _RANDOM.randint(100_000, 5_000_000)
            cur.execute(
                "INSERT OR REPLACE INTO stock_prices(trade_date, closing_price, volume) VALUES (?,?,?)",
                (d.isoformat(), round(price, 2), volume),
            )

    con.commit()


def populate_holidays(con: sqlite3.Connection):
    """Insert some US market holidays to add irrelevant noise."""
    cur = con.cursor()
    holidays = [
        ("2010-12-25", "Christmas Day"),
        ("2010-01-01", "New Year\u2019s Day"),
        ("2009-12-25", "Christmas Day"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO holidays(holiday_date, description) VALUES (?,?)",
        holidays,
    )
    con.commit()

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    con = make_connection(args.output)
    try:
        initialise_schema(con)
        populate_years(con)
        populate_option_assumptions(con)
        populate_stock_prices(con)
        populate_holidays(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
