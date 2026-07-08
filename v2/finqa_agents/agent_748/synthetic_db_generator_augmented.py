import argparse
import sqlite3
from datetime import date, timedelta
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
This **augmented** database is intentionally richer than the minimal version
created in `synthetic_db_generator.py`.  The goal is to introduce additional
joins, indirections and irrelevant information so that an autonomous agent
cannot trivially retrieve the key facts in a single hop, while *still*
containing a clean path that leads to the right answer.

Schema overview
===============
company
    id          INTEGER  PK
    ticker      TEXT     UNIQUE
    name        TEXT

quarter
    id          INTEGER  PK
    company_id  INTEGER  FK → company(id)
    fiscal_year INTEGER
    quarter_no  INTEGER   -- values 1..4

price_stat
    id          INTEGER  PK
    quarter_id  INTEGER  FK → quarter(id)
    stat_type   TEXT      -- 'high', 'low', 'avg', etc.
    price       REAL

trading_day
    id          INTEGER  PK
    company_id  INTEGER  FK → company(id)
    trade_date  TEXT      -- ISO date

trading_day_price
    id          INTEGER  PK
    trading_day_id INTEGER  FK → trading_day(id)
    price_type     TEXT     -- 'open', 'close', 'high', 'low'
    price          REAL

Only a *subset* of the rows is actually necessary to reproduce the reasoning
chain that yields the 23.7 % answer, but we deliberately add extra companies,
quarters and trading-day records as distractors.
"""

TARGET_COMPANY_TICKER = "REG"      # The company referred to in the narrative.
OTHER_COMPANY_TICKERS = ["FOO", "BAR", "BAZ"]


# ---------------------------------------------------------------------------
#  Helper functions
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS trading_day_price;
        DROP TABLE IF EXISTS trading_day;
        DROP TABLE IF EXISTS price_stat;
        DROP TABLE IF EXISTS quarter;
        DROP TABLE IF EXISTS company;

        CREATE TABLE company (
            id      INTEGER PRIMARY KEY,
            ticker  TEXT UNIQUE NOT NULL,
            name    TEXT NOT NULL
        );

        CREATE TABLE quarter (
            id          INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            quarter_no  INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );

        CREATE TABLE price_stat (
            id         INTEGER PRIMARY KEY,
            quarter_id INTEGER NOT NULL,
            stat_type  TEXT NOT NULL,
            price      REAL NOT NULL,
            FOREIGN KEY(quarter_id) REFERENCES quarter(id)
        );

        CREATE TABLE trading_day (
            id          INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL,
            trade_date  TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );

        CREATE TABLE trading_day_price (
            id              INTEGER PRIMARY KEY,
            trading_day_id  INTEGER NOT NULL,
            price_type      TEXT NOT NULL,
            price           REAL NOT NULL,
            FOREIGN KEY(trading_day_id) REFERENCES trading_day(id)
        );
        """
    )
    conn.commit()


def _insert_companies(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the target company first – id will be 1.
    cur.execute(
        "INSERT INTO company (ticker, name) VALUES (?, ?)",
        (TARGET_COMPANY_TICKER, "Registrant Corp."),
    )

    # Insert a couple of decoy companies.
    for ticker in OTHER_COMPANY_TICKERS:
        cur.execute(
            "INSERT INTO company (ticker, name) VALUES (?, ?)",
            (ticker, f"{ticker} Industries")
        )
    conn.commit()


def _insert_quarterly_prices(conn: sqlite3.Connection):
    """Populate `quarter` and `price_stat` tables.

    We record *all* 2004 quarters for all companies so that the agent has to
    pick the right company AND the right quarter.  Only the row `(REG, 2004,
    Q4, stat_type='low')` with value 15.19 is crucial for the final answer.
    """
    cur = conn.cursor()

    # Helper: add a quarter row and return its id.
    def add_quarter(company_ticker: str, year: int, q_no: int):
        cur.execute("SELECT id FROM company WHERE ticker = ?", (company_ticker,))
        company_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO quarter (company_id, fiscal_year, quarter_no) VALUES (?,?,?)",
            (company_id, year, q_no),
        )
        return cur.lastrowid

    # Prices for REG (realistic values from the disclosure).
    reg_quarter_data = [
        (2004, 1, 13.12, 9.89),
        (2004, 2, 16.00, 11.13),
        (2004, 3, 15.85, 13.10),
        (2004, 4, 18.75, 15.19),  # Needed
    ]
    for year, q_no, high, low in reg_quarter_data:
        qid = add_quarter(TARGET_COMPANY_TICKER, year, q_no)
        cur.execute(
            "INSERT INTO price_stat (quarter_id, stat_type, price) VALUES (?,?,?)",
            (qid, "high", high),
        )
        cur.execute(
            "INSERT INTO price_stat (quarter_id, stat_type, price) VALUES (?,?,?)",
            (qid, "low", low),
        )

    # Generate random-but-plausible quarterly stats for the "noise" companies.
    for ticker in OTHER_COMPANY_TICKERS:
        base_price = random.uniform(5, 50)
        for year in (2004, 2005):
            for q_no in range(1, 5):
                high = round(base_price * random.uniform(0.9, 1.2), 2)
                low = round(high * random.uniform(0.7, 0.95), 2)
                qid = add_quarter(ticker, year, q_no)
                cur.execute(
                    "INSERT INTO price_stat (quarter_id, stat_type, price) VALUES (?,?,?)",
                    (qid, "high", high),
                )
                cur.execute(
                    "INSERT INTO price_stat (quarter_id, stat_type, price) VALUES (?,?,?)",
                    (qid, "low", low),
                )
    conn.commit()


def _insert_daily_prices(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper: ensure trading_day row exists and return its id.
    def get_or_create_trading_day(company_id: int, iso_date: str):
        cur.execute(
            "SELECT id FROM trading_day WHERE company_id = ? AND trade_date = ?",
            (company_id, iso_date),
        )
        row = cur.fetchone()
        if row:
            return row[0]
        cur.execute(
            "INSERT INTO trading_day (company_id, trade_date) VALUES (?, ?)",
            (company_id, iso_date),
        )
        return cur.lastrowid

    # Insert the *crucial* closing price for REG on 2005-03-18.
    cur.execute("SELECT id FROM company WHERE ticker = ?", (TARGET_COMPANY_TICKER,))
    reg_company_id = cur.fetchone()[0]

    date_str = date(2005, 3, 18).isoformat()
    td_id = get_or_create_trading_day(reg_company_id, date_str)
    cur.execute(
        "INSERT INTO trading_day_price (trading_day_id, price_type, price) VALUES (?,?,?)",
        (td_id, "close", 18.79),
    )

    # Add *lots* of irrelevant daily data to increase noise.
    for ticker in OTHER_COMPANY_TICKERS:
        cur.execute("SELECT id FROM company WHERE ticker = ?", (ticker,))
        comp_id = cur.fetchone()[0]
        # create 20 random days in 2005
        start_d = date(2005, 1, 1)
        for _ in range(20):
            random_day = start_d + timedelta(days=random.randint(0, 180))
            day_id = get_or_create_trading_day(comp_id, random_day.isoformat())
            close_price = round(random.uniform(5, 100), 2)
            cur.execute(
                "INSERT INTO trading_day_price (trading_day_id, price_type, price) VALUES (?,?,?)",
                (day_id, random.choice(["open", "close", "high", "low"]), close_price),
            )
    conn.commit()


# ---------------------------------------------------------------------------
#  Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        _create_schema(conn)
        _insert_companies(conn)
        _insert_quarterly_prices(conn)
        _insert_daily_prices(conn)
        print(f"Augmented synthetic database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
