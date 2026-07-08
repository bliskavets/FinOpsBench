import argparse
import sqlite3
import os
import random
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Constants mirroring the "ground-truth" yearly values that are necessary
# for the question we want to answer.  We purposely rename the investments
# and add extra tables / rows to create a more complex schema.
# ---------------------------------------------------------------------------
YEARS = [
    "2010-12-31",
    "2011-12-31",
    "2012-12-31",
    "2013-12-31",
    "2014-12-31",
    "2015-12-31",
]

KEY_INVESTMENTS = {
    # human-readable name -> (ticker, category, yearly prices)
    "Humana Inc.": (
        "HUM",
        "Healthcare Provider",
        [100, 162, 128, 195, 274, 343],
    ),
    "S&P 500 Index": (
        "SPX",
        "Equity Index",
        [100, 102, 118, 157, 178, 181],
    ),
    "Peer Group Healthcare Providers Index": (
        "PEER",
        "Healthcare Index",
        [100, 110, 129, 177, 226, 239],
    ),
}

# We will sprinkle some distracting investments with random data so that any
# agent must pick the correct ones through reasoning and tool usage.
DISTRACTOR_INVESTMENTS = {
    "Acme Corp.": ("ACME", "Industrial", None),
    "Global Bond Index": ("GBI", "Fixed Income Index", None),
    "Crypto Total Market": ("CRYPTO", "Digital Assets", None),
}

# ---------------------------------------------------------------------------
# Helper functions to create schema & populate data
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    """Create a richer set of tables than the basic version."""
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS investments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            ticker      TEXT NOT NULL UNIQUE,
            category    TEXT NOT NULL
        );

        /* Historical prices (could be daily, we will at least store the yearly ones) */
        CREATE TABLE IF NOT EXISTS prices (
            investment_id   INTEGER NOT NULL,
            date            TEXT NOT NULL,
            price           REAL NOT NULL,
            PRIMARY KEY (investment_id, date),
            FOREIGN KEY (investment_id) REFERENCES investments(id)
        );

        /* Irrelevant but realistic table that can throw agents off-track. */
        CREATE TABLE IF NOT EXISTS dividends (
            investment_id   INTEGER NOT NULL,
            ex_date         TEXT NOT NULL,
            dividend        REAL NOT NULL,
            PRIMARY KEY (investment_id, ex_date),
            FOREIGN KEY (investment_id) REFERENCES investments(id)
        );
        """
    )


def insert_investment(cur: sqlite3.Cursor, name: str, ticker: str, category: str) -> int:
    cur.execute(
        """INSERT INTO investments (name, ticker, category) VALUES (?, ?, ?);""",
        (name, ticker, category),
    )
    return cur.lastrowid


def populate_key_prices(cur: sqlite3.Cursor, inv_id: int, yearly_prices):
    for date_str, price in zip(YEARS, yearly_prices):
        cur.execute(
            """INSERT INTO prices (investment_id, date, price) VALUES (?, ?, ?);""",
            (inv_id, date_str, price),
        )

    # Also generate some random monthly prices in between to add noise
    start_year = datetime.strptime("2010-01-31", "%Y-%m-%d")
    end_year = datetime.strptime("2015-11-30", "%Y-%m-%d")
    curr = start_year
    while curr <= end_year:
        # Do not overwrite yearly prices already inserted
        date_iso = curr.strftime("%Y-%m-%d")
        if date_iso not in YEARS:
            # Linear interpolation around yearly price just for realism
            base_price = yearly_prices[0]
            price_noise = base_price * (1 + random.uniform(-0.3, 0.3))
            cur.execute(
                "INSERT OR IGNORE INTO prices (investment_id, date, price) VALUES (?, ?, ?);",
                (inv_id, date_iso, round(price_noise, 2)),
            )
        # move one month ahead
        next_month = curr.replace(day=28) + timedelta(days=4)  # this will never fail
        curr = next_month - timedelta(days=next_month.day - 1)


def populate_dividends(cur: sqlite3.Cursor, inv_id: int):
    # purely decorative; quarterly dividends
    date_obj = datetime.strptime("2010-03-15", "%Y-%m-%d")
    end_date = datetime.strptime("2015-12-15", "%Y-%m-%d")
    while date_obj <= end_date:
        cur.execute(
            "INSERT OR IGNORE INTO dividends (investment_id, ex_date, dividend) VALUES (?, ?, ?);",
            (inv_id, date_obj.strftime("%Y-%m-%d"), round(random.uniform(0.1, 1.0), 2)),
        )
        # next quarter (~90 days)
        date_obj += timedelta(days=90)


def populate_data(cur: sqlite3.Cursor):
    """Populate both the key data and distractors."""

    # First insert key investments that are required for the answer
    for name, (ticker, category, yearly_prices) in KEY_INVESTMENTS.items():
        inv_id = insert_investment(cur, name, ticker, category)
        populate_key_prices(cur, inv_id, yearly_prices)
        populate_dividends(cur, inv_id)  # even though dividends are irrelevant

    # Now add distractor investments with fully random data
    for name, (ticker, category, _) in DISTRACTOR_INVESTMENTS.items():
        inv_id = insert_investment(cur, name, ticker, category)
        # create 6 years of random yearly closing prices in similar range
        yearly_prices = [round(random.uniform(50, 350), 2) for _ in YEARS]
        populate_key_prices(cur, inv_id, yearly_prices)
        populate_dividends(cur, inv_id)


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main(output_path: str):
    # Make results deterministic-ish
    random.seed(42)

    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with extra complexity."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the SQLite DB to generate."
    )
    args = parser.parse_args()

    main(args.output)
