import argparse
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
import random

"""Synthetic DB generator (augmented version)

This augmented generator produces a richer schema and much more data than the
minimal version.  The goal is to create more potential distraction for an
agent while *still* preserving the critical information required to answer the
question about the average number of shares per registered holder as of
2008-02-29 for the registrant company.

Schema overview
===============
company
    id              INTEGER  primary-key
    ticker          TEXT     unique, short code
    name            TEXT     full legal name

share_ledger
    id              INTEGER  primary-key
    company_id      INTEGER  FK→company.id
    record_date     TEXT     ISO date (YYYY-MM-DD)
    shares_outstanding INTEGER

holder_statistics
    id              INTEGER  primary-key
    company_id      INTEGER  FK→company.id
    record_date     TEXT     ISO date (YYYY-MM-DD)
    registered_holders INTEGER

price_history     -- *irrelevant* for our task, added for noise
    id              INTEGER  primary-key
    company_id      INTEGER  FK→company.id
    trade_date      TEXT     ISO date
    close_price     REAL
"""

random.seed(42)  # deterministic noise

TARGET_COMPANY = {
    "ticker": "REG",
    "name": "RegistrantCo, Inc.",
    # Critical data row (must be present)
    "critical": {
        "date": "2008-02-29",
        "shares": 395_748_826,
        "holders": 528,
    },
}

# Some distractor companies with random data
DISTRACTOR_COMPANIES = [
    ("ACM", "Acme Corp"),
    ("GLX", "Globex Corporation"),
    ("ITX", "Initech Ltd."),
    ("UMB", "Umbrella Corp"),
]

START_DATE = datetime(2006, 1, 1)
END_DATE = datetime(2008, 12, 31)
DATE_STEP = timedelta(days=30)  # roughly monthly entries


def _daterange(start: datetime, end: datetime, step: timedelta):
    current = start
    while current <= end:
        yield current
        current += step


def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK support
    cur.execute("PRAGMA foreign_keys = ON;")

    # ---------------------------
    # Create tables
    # ---------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS company (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker  TEXT UNIQUE NOT NULL,
            name    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS share_ledger (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id          INTEGER NOT NULL,
            record_date         TEXT NOT NULL,
            shares_outstanding  INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );

        CREATE TABLE IF NOT EXISTS holder_statistics (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id          INTEGER NOT NULL,
            record_date         TEXT NOT NULL,
            registered_holders  INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );

        CREATE TABLE IF NOT EXISTS price_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            trade_date  TEXT NOT NULL,
            close_price REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );
        """
    )

    # ---------------------------
    # Insert companies
    # ---------------------------
    companies = [TARGET_COMPANY["ticker"]] + [c[0] for c in DISTRACTOR_COMPANIES]

    for ticker, name in [(TARGET_COMPANY["ticker"], TARGET_COMPANY["name"])] + DISTRACTOR_COMPANIES:
        cur.execute(
            "INSERT OR IGNORE INTO company (ticker, name) VALUES (?, ?);",
            (ticker, name),
        )

    # Map ticker → id for FK usage
    cur.execute("SELECT id, ticker FROM company;")
    company_id_by_ticker = {ticker: cid for cid, ticker in cur.fetchall()}

    # ---------------------------
    # Generate data for distractor companies
    # ---------------------------
    for ticker, _ in DISTRACTOR_COMPANIES:
        cid = company_id_by_ticker[ticker]
        for dt in _daterange(START_DATE, END_DATE, DATE_STEP):
            # Random but plausible numbers
            shares = random.randint(50_000_000, 800_000_000)
            holders = random.randint(100, 5000)
            price = round(random.uniform(10, 200), 2)

            cur.execute(
                "INSERT INTO share_ledger (company_id, record_date, shares_outstanding) VALUES (?, ?, ?);",
                (cid, dt.strftime("%Y-%m-%d"), shares),
            )
            cur.execute(
                "INSERT INTO holder_statistics (company_id, record_date, registered_holders) VALUES (?, ?, ?);",
                (cid, dt.strftime("%Y-%m-%d"), holders),
            )
            cur.execute(
                "INSERT INTO price_history (company_id, trade_date, close_price) VALUES (?, ?, ?);",
                (cid, dt.strftime("%Y-%m-%d"), price),
            )

    # ---------------------------
    # Generate data for *target* company (RegistrantCo)
    # ---------------------------
    cid = company_id_by_ticker[TARGET_COMPANY["ticker"]]

    for dt in _daterange(START_DATE, END_DATE, DATE_STEP):
        iso_date = dt.strftime("%Y-%m-%d")
        # Use deterministic pseudo-random variations around a baseline
        base_shares = 380_000_000
        shares_variation = random.randint(-5_000_000, 5_000_000)
        shares_outstanding = base_shares + shares_variation

        base_holders = 600
        holders_variation = random.randint(-100, 100)
        registered_holders = max(1, base_holders + holders_variation)

        # Overwrite with *true* critical data exactly on 2008-02-29
        if iso_date == TARGET_COMPANY["critical"]["date"]:
            shares_outstanding = TARGET_COMPANY["critical"]["shares"]
            registered_holders = TARGET_COMPANY["critical"]["holders"]

        # Insert records
        cur.execute(
            "INSERT INTO share_ledger (company_id, record_date, shares_outstanding) VALUES (?, ?, ?);",
            (cid, iso_date, shares_outstanding),
        )
        cur.execute(
            "INSERT INTO holder_statistics (company_id, record_date, registered_holders) VALUES (?, ?, ?);",
            (cid, iso_date, registered_holders),
        )
        # price history (noise)
        price = round(random.uniform(30, 60), 2)
        cur.execute(
            "INSERT INTO price_history (company_id, trade_date, close_price) VALUES (?, ?, ?);",
            (cid, iso_date, price),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directories exist
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    create_database(args.output)


if __name__ == "__main__":
    main()