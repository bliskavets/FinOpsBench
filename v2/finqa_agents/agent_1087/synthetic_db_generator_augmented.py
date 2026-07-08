import argparse
import os
import sqlite3
from datetime import datetime, timedelta

"""
Augmented synthetic-database generator (FIXED)
---------------------------------------------
The previous version crashed when inserting a dividend row dated
"2005-03-15" because that date had not been inserted into the
`calendar_dates` table (we only created a ±10-day window around the
anchor date 2005-03-28 which starts at 2005-03-18).

The bug is fixed by introducing the helper `_ensure_calendar_date()` that
inserts the missing date on-demand (and returns its `date_id`).  This
keeps the original ±10-day window logic intact while guaranteeing that
any subsequent code can safely reference arbitrary dates.
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _iso(date_str: str) -> str:
    """Convert 'March 28, 2005' → '2005-03-28'."""
    return datetime.strptime(date_str, "%B %d, %Y").strftime("%Y-%m-%d")


def _daterange(center: datetime, days_before: int, days_after: int):
    """Yield dates from center-days_before … center+days_after."""
    for offset in range(-days_before, days_after + 1):
        yield center + timedelta(days=offset)

# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    # ---- lookup tables ----
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS instruments (
            instrument_id INTEGER PRIMARY KEY,
            ticker        TEXT UNIQUE,
            name          TEXT,
            class         TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS calendar_dates (
            date_id       INTEGER PRIMARY KEY,
            date_iso      TEXT UNIQUE,
            is_trading_day INTEGER
        );
        """
    )

    # ---- fact tables ----
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS price_series (
            price_id      INTEGER PRIMARY KEY,
            instrument_id INTEGER,
            date_id       INTEGER,
            price_type    TEXT,
            price_value   REAL,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id),
            FOREIGN KEY (date_id)       REFERENCES calendar_dates(date_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS holder_records (
            record_id     INTEGER PRIMARY KEY,
            instrument_id INTEGER,
            date_id       INTEGER,
            holder_type   TEXT,
            holder_count  INTEGER,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id),
            FOREIGN KEY (date_id)       REFERENCES calendar_dates(date_id)
        );
        """
    )

    # ---- purely distractor tables ----
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS corporate_events (
            event_id      INTEGER PRIMARY KEY,
            instrument_id INTEGER,
            event_date_id INTEGER,
            event_type    TEXT,
            details       TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividends (
            dividend_id   INTEGER PRIMARY KEY,
            instrument_id INTEGER,
            ex_date_id    INTEGER,
            amount        REAL
        );
        """
    )

    con.commit()

# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def _ensure_calendar_date(cur: sqlite3.Cursor, dateid: dict, iso: str) -> int:
    """Guarantee that *iso* exists in calendar_dates and return its id."""
    if iso in dateid:
        return dateid[iso]
    # assign a new id deterministically – max(existing)+1
    new_id = (max(dateid.values()) if dateid else 0) + 1
    cur.execute(
        "INSERT INTO calendar_dates (date_id, date_iso, is_trading_day) VALUES (?,?,?);",
        (new_id, iso, 1),
    )
    dateid[iso] = new_id
    return new_id


def populate_data(con: sqlite3.Connection):
    import random

    cur = con.cursor()

    # ---- Insert instruments ----
    instruments = [
        (1, "CMKTX", "Capital Markets Corp", "COMMON_STOCK"),
        (2, "ZZZT", "ZetaZetaZeta Telecom", "COMMON_STOCK"),
        (3, "CMKTX.P", "Capital Markets Corp Preferred", "PREF"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO instruments (instrument_id, ticker, name, class) VALUES (?,?,?,?);",
        instruments,
    )

    # ---- Insert calendar dates (±10 days window around target) ----
    target = datetime.strptime("2005-03-28", "%Y-%m-%d")
    date_rows = []
    for idx, d in enumerate(_daterange(target, 10, 10), start=1):
        date_rows.append((idx, d.strftime("%Y-%m-%d"), 1))
    cur.executemany(
        "INSERT OR IGNORE INTO calendar_dates (date_id, date_iso, is_trading_day) VALUES (?,?,?);",
        date_rows,
    )

    # Build iso→id map for later inserts
    dateid = {row[1]: row[0] for row in date_rows}

    # Helper lambda to assure dates exist
    get_date_id = lambda iso: _ensure_calendar_date(cur, dateid, iso)

    # ---------------------------------------------------------------------
    # PRICE DATA
    # ---------------------------------------------------------------------
    # Required fact
    cur.execute(
        "INSERT OR REPLACE INTO price_series (instrument_id, date_id, price_type, price_value) VALUES (?,?,?,?);",
        (1, dateid["2005-03-28"], "close", 10.26),
    )

    # Distractor prices (other days)
    for iso, close in [
        ("2005-03-25", 10.00),
        ("2005-03-29", 10.50),
        ("2005-03-30", 10.40),
    ]:
        cur.execute(
            "INSERT OR IGNORE INTO price_series (instrument_id, date_id, price_type, price_value) VALUES (?,?,?,?);",
            (1, dateid[iso], "close", close),
        )

    # open/high/low to confuse
    for iso in list(dateid.keys()):
        if iso == "2005-03-28":
            continue
        for ptype in ("open", "high", "low"):
            cur.execute(
                "INSERT OR IGNORE INTO price_series (instrument_id, date_id, price_type, price_value) VALUES (?,?,?,?);",
                (1, dateid[iso], ptype, round(random.uniform(9.5, 11.0), 2)),
            )

    # Other instrument noise
    for iso in list(dateid.keys()):
        cur.execute(
            "INSERT OR IGNORE INTO price_series (instrument_id, date_id, price_type, price_value) VALUES (?,?,?,?);",
            (2, dateid[iso], "close", round(random.uniform(25.0, 35.0), 2)),
        )

    # ---------------------------------------------------------------------
    # HOLDER DATA
    # ---------------------------------------------------------------------
    cur.execute(
        "INSERT OR REPLACE INTO holder_records (instrument_id, date_id, holder_type, holder_count) VALUES (?,?,?,?);",
        (1, dateid["2005-03-28"], "holders_of_record", 188),
    )

    for iso, cnt in [("2005-03-25", 190), ("2005-03-29", 187)]:
        cur.execute(
            "INSERT OR IGNORE INTO holder_records (instrument_id, date_id, holder_type, holder_count) VALUES (?,?,?,?);",
            (1, dateid[iso], "holders_of_record", cnt),
        )

    for iso in ("2005-03-28", "2005-03-29"):
        cur.execute(
            "INSERT OR IGNORE INTO holder_records (instrument_id, date_id, holder_type, holder_count) VALUES (?,?,?,?);",
            (1, dateid[iso], "beneficial_owners", 5000),
        )

    # Other instrument noise
    for iso in list(dateid.keys()):
        cur.execute(
            "INSERT OR IGNORE INTO holder_records (instrument_id, date_id, holder_type, holder_count) VALUES (?,?,?,?);",
            (2, dateid[iso], "holders_of_record", random.randint(50, 120)),
        )

    # ---------------------------------------------------------------------
    # CORPORATE EVENTS & DIVIDENDS (noise)
    # ---------------------------------------------------------------------

    # Ensure the 15-March date is in the calendar
    march15_id = get_date_id("2005-03-15")

    cur.execute(
        "INSERT OR IGNORE INTO corporate_events (instrument_id, event_date_id, event_type, details) VALUES (?,?,?,?);",
        (1, dateid["2005-03-28"], "EARNINGS_RELEASE", "Q1 guidance"),
    )

    cur.execute(
        "INSERT OR IGNORE INTO dividends (instrument_id, ex_date_id, amount) VALUES (?,?,?);",
        (1, march15_id, 0.00),
    )

    con.commit()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created/overwritten",
    )
    args = parser.parse_args()

    if os.path.exists(args.output):
        os.remove(args.output)

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
