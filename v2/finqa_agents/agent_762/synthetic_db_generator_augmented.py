import argparse
import sqlite3
from random import randint, uniform
from datetime import datetime, timedelta

"""
This augmented DB generator builds a richer schema than the minimal version.
It introduces the following tables:
 1. accounts              – master list of account entities.
 2. balance_snapshots      – point-in-time account balances.
 3. financial_events       – miscellaneous account-specific cash-flows (noise, not required).
The data set now contains a variety of accounts and many additional records that are NOT
necessary for the target question.  The information required for the answer is still
present, but the agent will have to (a) identify the correct account and (b) fetch the two
relevant snapshots among many decoys, thereby increasing the reasoning depth.
"""

LEVEL3_ACCOUNT_NAME = "Level 3 Fair Value Measurement"  # canonical name used by tools


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # accounts table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            account_name  TEXT    NOT NULL UNIQUE,
            account_type  TEXT    NOT NULL
        )
        """
    )

    # point-in-time balances
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS balance_snapshots (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id    INTEGER NOT NULL,
            snapshot_date DATE    NOT NULL,
            balance       REAL    NOT NULL,
            note          TEXT,
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
        """
    )

    # Extra noisy table (not required for the computation but increases complexity)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_events (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id    INTEGER  NOT NULL,
            event_date    DATE     NOT NULL,
            event_type    TEXT,
            amount        REAL,
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
        """
    )

    conn.commit()


def seed_accounts(cur):
    """Insert a diverse set of accounts. Returns dict name -> id."""
    accounts = [
        ("Cash and Cash Equivalents", "Asset"),
        ("Accounts Receivable", "Asset"),
        (LEVEL3_ACCOUNT_NAME, "Investment"),  # <- the one we care about
        ("Level 2 Fair Value Measurement", "Investment"),
        ("Inventory", "Asset"),
        ("Long-Term Debt", "Liability"),
        ("Shareholders' Equity", "Equity"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO accounts (account_name, account_type) VALUES (?, ?)",
        accounts,
    )
    cur.execute("SELECT id, account_name FROM accounts")
    return {name: acc_id for acc_id, name in cur.fetchall()}


def seed_balance_snapshots(cur, account_ids):
    """Populate many snapshots across several years (2013-2017)."""
    start_year, end_year = 2013, 2017
    for name, acc_id in account_ids.items():
        # generate a baseline starting value (random noise for distractors)
        base = uniform(50, 500)
        current_value = base
        for year in range(start_year, end_year + 1):
            # Two key dates each year: Jan-01 and Dec-31
            jan1 = f"{year}-01-01"
            dec31 = f"{year}-12-31"
            # random walk (+/- up to 15 % per year)
            change_pct = uniform(-0.15, 0.20)
            end_value = current_value * (1 + change_pct)

            # Special case: inject the authoritative figures for Level 3 account in 2015
            if name == LEVEL3_ACCOUNT_NAME and year == 2015:
                current_value = 127.0  # overwrite baseline for Jan-01-2015
                end_value = 136.0      # overwrite baseline for Dec-31-2015

            # insert snapshots
            cur.executemany(
                "INSERT INTO balance_snapshots (account_id, snapshot_date, balance, note) VALUES (?, ?, ?, ?)",
                [
                    (acc_id, jan1, round(current_value, 2), f"Opening balance {year}"),
                    (acc_id, dec31, round(end_value, 2), f"Closing balance {year}"),
                ],
            )
            current_value = end_value  # carry forward


def seed_financial_events(cur, account_ids):
    """Add hundreds of random financial events to create distracting data."""
    events_per_account = 50
    for acc_name, acc_id in account_ids.items():
        for _ in range(events_per_account):
            # generate a pseudo-random date between 2013-01-01 and 2017-12-31
            day_offset = randint(0, (datetime(2017, 12, 31) - datetime(2013, 1, 1)).days)
            event_date = datetime(2013, 1, 1) + timedelta(days=day_offset)
            amount = round(uniform(-20_000, 20_000), 2)
            event_type = "INFLOW" if amount >= 0 else "OUTFLOW"
            cur.execute(
                "INSERT INTO financial_events (account_id, event_date, event_type, amount) VALUES (?, ?, ?, ?)",
                (acc_id, event_date.strftime("%Y-%m-%d"), event_type, amount),
            )


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    account_ids = seed_accounts(cur)
    seed_balance_snapshots(cur, account_ids)
    seed_financial_events(cur, account_ids)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database file (will be overwritten if exists)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
