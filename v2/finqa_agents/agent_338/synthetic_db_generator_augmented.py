import argparse
import sqlite3
from datetime import datetime
from typing import Dict, List, Tuple

"""Synthetic Database Generator – Augmented Version

This generator produces a *richer* SQLite schema than the minimal one that was
used for the straight-forward solution.  The goal is to introduce extra tables
and rows that are **not** required to answer the question but that make the
search space larger for an agentic model.

Schema overview
===============

companies
---------
    id            INTEGER  PRIMARY KEY AUTOINCREMENT
    ticker        TEXT     UNIQUE NOT NULL
    name          TEXT
    sector        TEXT
    inception_dt  DATE

indexes
-------
    id            INTEGER  PRIMARY KEY AUTOINCREMENT
    symbol        TEXT     UNIQUE NOT NULL  -- e.g. "SPX", "SPIT" (info-tech)
    name          TEXT
    category      TEXT

series_meta
-----------
    id            INTEGER  PRIMARY KEY AUTOINCREMENT
    entity_type   TEXT  CHECK (entity_type IN ('company', 'index')) NOT NULL
    entity_id     INTEGER NOT NULL
    metric        TEXT                 -- "total_return"  etc.
    base_currency TEXT  DEFAULT 'USD'
    base_date     DATE
    description   TEXT

performance_values
------------------
    series_id     INTEGER  NOT NULL  -- FK to series_meta.id
    as_of         DATE     NOT NULL
    value         REAL     NOT NULL  -- Indexed value (base = 100 on base_date)
    PRIMARY KEY (series_id, as_of)

The correct answer will still be obtainable through the *total_return* series
for Global Payments (ticker = "GPN") by comparing the values on 2002-05-31 and
2003-05-31.
The database now, however, additionally contains other companies, extra
indexes, and unneeded dates (noise) to increase difficulty.
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def mkdate(year: int, month: int = 5, day: int = 31) -> str:
    """Return ISO date string (YYYY-MM-DD).  Defaults to fiscal year-end 31-May."""
    return datetime(year, month, day).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Data payloads –  realistic yet synthetic
# ---------------------------------------------------------------------------

COMPANIES: List[Tuple[str, str, str, str]] = [
    # ticker,          name,                      sector,        inception_dt
    ("GPN", "Global Payments Inc.",             "Information Technology", "2001-01-01"),
    ("AAPL", "Apple Inc.",                      "Information Technology", "1980-12-12"),
    ("MSFT", "Microsoft Corporation",           "Information Technology", "1986-03-13"),
    ("AMZN", "Amazon.com, Inc.",               "Consumer Discretionary", "1997-05-15"),
]

INDEXES: List[Tuple[str, str, str]] = [
    # symbol,  name,                            category
    ("SPX",   "S&P 500",                       "broad_market"),
    ("SPIT",  "S&P Information Technology",    "sector"),
    ("NDX",   "NASDAQ 100",                   "broad_market"),  # noise only
]

# total-return index data for May-31 of each year (the only metric relevant to
# the task, but we will also sprinkle in unrelated monthly entries later).
TR_SERIES_VALUES: Dict[str, Dict[int, float]] = {
    # ticker / index symbol  -> {year : value}
    "GPN":  {
        2002: 100.00,
        2003:  94.20,
        2004: 129.77,
        2005: 193.30,
        2006: 260.35,
        2007: 224.24,
    },
    "SPX": {
        2002: 100.00,
        2003:  91.94,
        2004: 108.79,
        2005: 117.75,
        2006: 127.92,
        2007: 157.08,
    },
    "SPIT": {
        2002: 100.00,
        2003:  94.48,
        2004: 115.24,
        2005: 116.29,
        2006: 117.14,
        2007: 144.11,
    },
    # Noise: Apple etc. – fabricate plausible numbers
    "AAPL": {
        2002: 100.00,
        2003:  74.12,
        2004: 105.34,
        2005: 170.21,
        2006: 214.55,
        2007: 402.33,
    },
    "MSFT": {
        2002: 100.00,
        2003:  89.11,
        2004:  95.42,
        2005:  94.80,
        2006: 102.15,
        2007: 129.66,
    },
    "AMZN": {
        2002: 100.00,
        2003: 150.20,
        2004: 130.12,
        2005: 121.90,
        2006: 140.55,
        2007: 182.77,
    },
}


# ---------------------------------------------------------------------------
# Core implementation
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor) -> None:
    """Create tables (dropping any that already exist to remain idempotent)."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS performance_values;
        DROP TABLE IF EXISTS series_meta;
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS indexes;

        CREATE TABLE companies (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker        TEXT UNIQUE NOT NULL,
            name          TEXT,
            sector        TEXT,
            inception_dt  DATE
        );

        CREATE TABLE indexes (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol   TEXT UNIQUE NOT NULL,
            name     TEXT,
            category TEXT
        );

        CREATE TABLE series_meta (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_type   TEXT CHECK (entity_type IN ('company','index')) NOT NULL,
            entity_id     INTEGER NOT NULL,
            metric        TEXT NOT NULL,
            base_currency TEXT DEFAULT 'USD',
            base_date     DATE,
            description   TEXT
        );

        CREATE TABLE performance_values (
            series_id INTEGER NOT NULL,
            as_of     DATE    NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (series_id, as_of),
            FOREIGN KEY(series_id) REFERENCES series_meta(id)
        );
        """
    )


def populate_static_entities(cur: sqlite3.Cursor) -> Tuple[Dict[str, int], Dict[str, int]]:
    """Insert into companies & indexes; return lookup dictionaries."""
    cur.executemany(
        "INSERT INTO companies (ticker, name, sector, inception_dt) VALUES (?,?,?,?)",
        COMPANIES,
    )
    cur.executemany(
        "INSERT INTO indexes (symbol, name, category) VALUES (?,?,?)",
        INDEXES,
    )

    # Build maps for fast lookup
    company_id_map = {
        row[1]: row[0]
        for row in cur.execute("SELECT id, ticker FROM companies")
    }
    index_id_map = {
        row[1]: row[0]
        for row in cur.execute("SELECT id, symbol FROM indexes")
    }
    return company_id_map, index_id_map


def create_series_records(cur: sqlite3.Cursor, company_map: Dict[str, int], index_map: Dict[str, int]) -> Dict[str, int]:
    """Insert rows into series_meta for the *total_return* metric and return mapping symbol→series_id."""
    series_id_of: Dict[str, int] = {}

    # Handle companies
    for ticker in company_map:
        cur.execute(
            """
            INSERT INTO series_meta (entity_type, entity_id, metric, base_date, description)
            VALUES ('company', ?, 'total_return', ?, 'Synthetic total return series')
            """,
            (company_map[ticker], mkdate(2002),),
        )
        series_id_of[ticker] = cur.lastrowid

    # Handle indexes
    for symbol in index_map:
        cur.execute(
            """
            INSERT INTO series_meta (entity_type, entity_id, metric, base_date, description)
            VALUES ('index', ?, 'total_return', ?, 'Synthetic total return series')
            """,
            (index_map[symbol], mkdate(2002),),
        )
        series_id_of[symbol] = cur.lastrowid

    return series_id_of


def insert_performance_values(cur: sqlite3.Cursor, series_id_of: Dict[str, int]):
    """Populate performance_values table with yearly May-31 values plus some monthly noise."""
    rows: List[Tuple[int, str, float]] = []

    for symbol, yearly_data in TR_SERIES_VALUES.items():
        sid = series_id_of[symbol]
        for yr, val in yearly_data.items():
            rows.append((sid, mkdate(yr), val))
            # add a couple of distracting monthly entries in the same year
            for month in [1, 7, 11]:  # Jan, Jul, Nov – irrelevant
                rows.append((sid, mkdate(yr, month, 28), val * (0.95 + month * 0.01)))

    cur.executemany(
        "INSERT INTO performance_values (series_id, as_of, value) VALUES (?,?,?)",
        rows,
    )


# ---------------------------------------------------------------------------
# Main entry
# ---------------------------------------------------------------------------

def create_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)

    company_map, index_map = populate_static_entities(cur)
    series_id_of = create_series_records(cur, company_map, index_map)
    insert_performance_values(cur, series_id_of)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
