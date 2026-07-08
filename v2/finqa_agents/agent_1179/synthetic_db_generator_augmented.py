import argparse
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
import random

"""
Augmented synthetic database generator (fixed version)
-----------------------------------------------------
The previous implementation failed if a *base* database already existed
because the schema of table `daily_prices` in that DB did **not** contain
column `security_id`.  The SQL statement

    CREATE TABLE IF NOT EXISTS daily_prices (... security_id ...)

therefore became a no-op (SQLite keeps the old definition).  Subsequent
INSERTs that referenced the new column yielded `OperationalError`.

The robust solution implemented below is to **drop** the potentially
existing tables up-front before creating the new (augmented) schema.
This guarantees a clean schema regardless of whether a previous version
of the DB is present.
"""

#######################################################################
# Schema helpers
#######################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # --- Wipe old schema that might conflict with the augmented one ----
    cur.executescript(
        """
        DROP TABLE IF EXISTS dividends;
        DROP TABLE IF EXISTS daily_prices;
        DROP TABLE IF EXISTS securities;
        """
    )

    # ------------------------------------------------------------------
    # Master list of securities
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE securities (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol        TEXT    NOT NULL UNIQUE,   -- e.g. "DISCK", "SP500"
            name          TEXT,
            type          TEXT    NOT NULL,          -- STOCK / INDEX / ETF / …
            listed_market TEXT                       -- e.g. NASDAQ, NYSE
        );
        """
    )

    # ------------------------------------------------------------------
    # Daily prices (uses foreign-key to `securities`)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE daily_prices (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            security_id INTEGER NOT NULL,
            trade_date  TEXT    NOT NULL,   -- YYYY-MM-DD
            close_price REAL    NOT NULL,
            currency    TEXT    NOT NULL DEFAULT 'USD',
            FOREIGN KEY (security_id) REFERENCES securities(id),
            UNIQUE (security_id, trade_date)
        );
        """
    )

    # ------------------------------------------------------------------
    # Extra noise table – dividends (not used by the main task)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE dividends (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            security_id INTEGER NOT NULL,
            ex_date     TEXT    NOT NULL,
            amount      REAL    NOT NULL,
            FOREIGN KEY (security_id) REFERENCES securities(id)
        );
        """
    )

    conn.commit()

#######################################################################
# Helper utilities
#######################################################################

def _insert_security(cur: sqlite3.Cursor, symbol: str, name: str, sec_type: str, market: str = "NASDAQ") -> int:
    cur.execute(
        "INSERT OR IGNORE INTO securities (symbol, name, type, listed_market) VALUES (?,?,?,?);",
        (symbol.upper(), name, sec_type.upper(), market.upper()),
    )
    cur.execute("SELECT id FROM securities WHERE symbol = ?", (symbol.upper(),))
    return int(cur.fetchone()[0])

def _date_range(start: str, end: str):
    """Yield ISO-formatted dates from *start* to *end* inclusive."""
    d1 = datetime.fromisoformat(start)
    d2 = datetime.fromisoformat(end)
    delta = timedelta(days=1)
    while d1 <= d2:
        yield d1.date().isoformat()
        d1 += delta

#######################################################################
# Data population (signal + plenty of noise)
#######################################################################

def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1) Insert securities that are relevant to the *question*
    disck_id = _insert_security(cur, "DISCK", "Discovery Holding Series C", "STOCK", "NASDAQ")
    sp500_id = _insert_security(cur, "SP500", "S&P 500 Composite Index", "INDEX", "N/A")

    # 2) Add a bunch of irrelevant securities for noise
    noise_symbols = [
        ("AAPL", "Apple Inc.", "STOCK"),
        ("MSFT", "Microsoft Corp.", "STOCK"),
        ("XOM", "Exxon Mobil Corp.", "STOCK"),
        ("DJI", "Dow Jones Industrial Average", "INDEX"),
        ("NDX", "NASDAQ-100 Index", "INDEX"),
        ("DISCA", "Discovery Holding Series A", "STOCK"),
        ("DISCB", "Discovery Holding Series B", "STOCK"),
    ]
    for sym, name, typ in noise_symbols:
        _insert_security(cur, sym, name, typ)

    # 3) Insert the *crucial* price rows exactly matching the scenario
    key_price_rows = [
        (disck_id, "2008-09-18", 100.00),
        (disck_id, "2008-09-30", 88.50),
        (disck_id, "2008-12-31", 83.69),
        (sp500_id, "2008-09-18", 100.00),
        (sp500_id, "2008-09-30", 96.54),
        (sp500_id, "2008-12-31", 74.86),
    ]

    # 4) Generate *lots* of irrelevant prices for the noise securities
    random.seed(42)
    noise_price_rows = []
    for sym, _, _ in noise_symbols:
        cur.execute("SELECT id FROM securities WHERE symbol = ?", (sym,))
        sec_id = int(cur.fetchone()[0])
        for date in _date_range("2007-01-02", "2009-12-31"):
            price = round(random.uniform(10, 300), 2)
            noise_price_rows.append((sec_id, date, price))

    cur.executemany(
        "INSERT OR IGNORE INTO daily_prices (security_id, trade_date, close_price) VALUES (?,?,?);",
        key_price_rows + noise_price_rows,
    )

    # 5) Sprinkle some dividend events for extra distraction
    dividend_rows = [
        (disck_id, "2008-10-15", 0.00),
        (sp500_id, "2008-10-30", 1.23),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO dividends (security_id, ex_date, amount) VALUES (?,?,?);",
        dividend_rows,
    )

    conn.commit()

#######################################################################
# CLI entry-point
#######################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite DB (fixed)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create / overwrite",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    # Connect (this will create the file if it doesn't exist)
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
