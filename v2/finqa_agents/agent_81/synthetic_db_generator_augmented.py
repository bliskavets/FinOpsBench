import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic DB – augmented & distractor-rich version
# ---------------------------------------------------------------------------
# Explanation (kept as comments, not visible to the agent):
#   * The original task could be solved by simply reading two balances.
#   * In the augmented DB we split the information into a starting-balance
#     table plus many granular daily "events" that change the balance.  
#   * Cumulative application of the events between 2010-01-02 and 2012-12-31
#     reconstructs the required closing balance (19 520).  
#   * A lot of unrelated rows (other years / categories) are inserted as
#     noise so that naïve enumeration is harder.
# ---------------------------------------------------------------------------

START_BALANCE_2010 = 25_621
CLOSING_BALANCE_2012 = 19_520  # sanity only, not stored directly


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def create_connection(db_path: str):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def initialise_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # base balances – one per year we care about + distractors
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS valuation_allowance_base (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date TEXT NOT NULL UNIQUE,   -- YYYY-MM-DD
            balance    INTEGER NOT NULL
        );
        """
    )

    # granular events that modify the running balance
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS valuation_allowance_event (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date  TEXT    NOT NULL,      -- YYYY-MM-DD
            amount      INTEGER NOT NULL,      -- + / -
            description TEXT,
            category    TEXT                   -- INCREASE / DECREASE / OTHER
        );
        """
    )

    # lots of irrelevant tables so that the DB looks realistic / messy
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pension_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snap_date TEXT,
            asset_class TEXT,
            value REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_indices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idx_date TEXT,
            index_name TEXT,
            close REAL
        );
        """
    )

    conn.commit()


# ----------------------------------------------------------------------------
# Data generation utilities
# ----------------------------------------------------------------------------

def seed_base_balances(cur: sqlite3.Cursor):
    """Insert several opening balances (some are decoys)."""
    base_rows = [
        ("2008-01-01", 30_000),
        ("2009-01-01", 27_000),
        ("2010-01-01", START_BALANCE_2010),  # needed
        ("2011-01-01", 23_788),              # matches 2010 closing – decoy
        ("2012-01-01", 21_579),              # matches 2011 closing – decoy
        ("2013-01-01", 19_520),              # matches 2012 closing – decoy
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO valuation_allowance_base (as_of_date, balance) VALUES (?, ?);",
        base_rows,
    )


def insert_event(cur: sqlite3.Cursor, date_str: str, amount: int, desc: str):
    category = "INCREASE" if amount > 0 else "DECREASE"
    cur.execute(
        "INSERT INTO valuation_allowance_event (event_date, amount, description, category) VALUES (?, ?, ?, ?);",
        (date_str, amount, desc, category),
    )


def seed_core_events(cur: sqlite3.Cursor):
    """Insert the handful of events that actually matter for 2010-2012."""
    # 2010 events
    insert_event(cur, "2010-03-31", +907, "Tax-position increase for 2010")
    insert_event(cur, "2010-09-30", -2740, "Tax-position decrease for 2010")

    # 2011 events
    insert_event(cur, "2011-04-15", +1525, "Tax-position increase for 2011")
    insert_event(cur, "2011-11-15", -3734, "Tax-position decrease for 2011")

    # 2012 events
    insert_event(cur, "2012-06-30", -2059, "Tax-position decrease for 2012")


def seed_noise_events(cur: sqlite3.Cursor):
    """Create many irrelevant events so agents cannot just SUM all rows."""
    random.seed(42)
    start_date = datetime(2008, 1, 2)
    end_date = datetime(2014, 12, 31)
    delta = end_date - start_date
    for _ in range(600):  # lots of distractors
        rand_days = random.randint(0, delta.days)
        event_date = start_date + timedelta(days=rand_days)
        amt = random.randint(-4000, 4000)
        # avoid accidentally recreating the real critical amounts
        if amt in {907, -2740, 1525, -3734, -2059}:
            amt += 1
        desc = "Noise event"
        insert_event(cur, event_date.strftime("%Y-%m-%d"), amt, desc)


def seed_pension_assets(cur: sqlite3.Cursor):
    random.seed(1)
    for year in range(2008, 2015):
        for asset_class in ("Equity", "Fixed Income", "REIT", "Cash"):
            value = round(random.uniform(10_000_000, 50_000_000), 2)
            cur.execute(
                "INSERT INTO pension_assets (snap_date, asset_class, value) VALUES (?, ?, ?);",
                (f"{year}-12-31", asset_class, value),
            )


def seed_market_indices(cur: sqlite3.Cursor):
    random.seed(2)
    idx_names = ["S&P 500", "NASDAQ", "DJIA"]
    for day_offset in range(0, 365 * 7, 17):  # sparse sampling
        date = datetime(2009, 1, 1) + timedelta(days=day_offset)
        for idx in idx_names:
            close = round(random.uniform(2000, 5000), 2)
            cur.execute(
                "INSERT INTO market_indices (idx_date, index_name, close) VALUES (?, ?, ?);",
                (date.strftime("%Y-%m-%d"), idx, close),
            )


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    seed_base_balances(cur)
    seed_core_events(cur)
    seed_noise_events(cur)
    seed_pension_assets(cur)
    seed_market_indices(cur)

    conn.commit()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main(output_path: str):
    Path(output_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(output_path)
    try:
        initialise_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite file.",
    )
    args = parser.parse_args()

    main(args.output)