"""Synthetic (augmented) finance DB generator
------------------------------------------------
This *augmented* generator produces a considerably richer schema than the
minimal version.  The extra indirection, auxiliary rows and irrelevant noise
make the environment harder for an autonomous agent to navigate while still
keeping the *correct* path to the answer fully intact.

Target question recap
~~~~~~~~~~~~~~~~~~~~~
    For how many common-stock shares did the company pay dividends in 2012
    (in millions)?

Answer formula (still valid)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    shares_mn = total_dividends_mn(2012, "common") \
                / SUM_{q=1..4} per_share_dividend_usd(2012, q, "common")

Schema (augmented)
~~~~~~~~~~~~~~~~~~
1. fiscal_years(year INTEGER PRIMARY KEY, start_date TEXT, end_date TEXT)
   – purely informational / distractor.

2. dividend_rates(
       rate_id    INTEGER PRIMARY KEY,
       currency   TEXT    NOT NULL,
       amount     REAL    NOT NULL    -- *per-share* amount
   )

3. dividend_declarations(
       decl_id      INTEGER PRIMARY KEY,
       fiscal_year  INTEGER NOT NULL,
       quarter      INTEGER NOT NULL,           -- 1 .. 4
       share_class  TEXT    NOT NULL,           -- e.g., "common", "preferred"
       rate_id      INTEGER NOT NULL,           -- FK → dividend_rates
       declaration_date TEXT,                   -- noise
       record_date      TEXT,                   -- noise
       payment_date     TEXT,                   -- noise
       FOREIGN KEY(rate_id) REFERENCES dividend_rates(rate_id)
   )

4. dividend_aggregates(
       fiscal_year INTEGER NOT NULL,
       share_class TEXT    NOT NULL,
       total_dividends_mn REAL NOT NULL,        -- *millions* of USD
       PRIMARY KEY (fiscal_year, share_class)
   )

Decoy / noise additions
~~~~~~~~~~~~~~~~~~~~~~~
• Rows for fiscal years 2010-2015.
• A secondary share class "preferred" with its own (irrelevant) dividends.
• Extra tables (performance_index_data) unrelated to dividends.
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from datetime import date
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – random but deterministic dates (noise only)
# ---------------------------------------------------------------------------

def _rand_date(year: int, month: int) -> str:
    """Return an ISO date within the given month (deterministic via RNG seed)."""
    random.seed(year * month)  # deterministic per (year, month)
    day = random.randint(1, 28)
    return date(year, month, day).isoformat()

# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            year INTEGER PRIMARY KEY,
            start_date TEXT,
            end_date   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividend_rates (
            rate_id  INTEGER PRIMARY KEY,
            currency TEXT    NOT NULL,
            amount   REAL    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividend_declarations (
            decl_id INTEGER PRIMARY KEY,
            fiscal_year INTEGER NOT NULL,
            quarter     INTEGER NOT NULL,
            share_class TEXT    NOT NULL,
            rate_id     INTEGER NOT NULL,
            declaration_date TEXT,
            record_date      TEXT,
            payment_date     TEXT,
            FOREIGN KEY(rate_id) REFERENCES dividend_rates(rate_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dividend_aggregates (
            fiscal_year INTEGER NOT NULL,
            share_class TEXT    NOT NULL,
            total_dividends_mn REAL NOT NULL,
            PRIMARY KEY (fiscal_year, share_class)
        );
        """
    )

    # Extra decoy table (never referenced by correct tools)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS performance_index_data (
            index_name TEXT,
            date       TEXT,
            value      REAL
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Data seeding utilities
# ---------------------------------------------------------------------------

def seed_fiscal_years(cur: sqlite3.Cursor, start: int = 2010, end: int = 2015):
    for yr in range(start, end + 1):
        cur.execute(
            """
            INSERT OR IGNORE INTO fiscal_years (year, start_date, end_date)
            VALUES (?, ?, ?)
            """,
            (
                yr,
                date(yr, 10, 29).isoformat(),  # placeholder
                date(yr + 1, 10, 28).isoformat(),  # placeholder
            ),
        )


def insert_rate(cur: sqlite3.Cursor, amount: float, currency: str = "USD") -> int:
    """Insert (or fetch existing) rate and return rate_id."""
    cur.execute(
        """
        SELECT rate_id FROM dividend_rates
         WHERE amount = ? AND currency = ?
        """,
        (amount, currency),
    )
    row = cur.fetchone()
    if row:
        return int(row[0])

    cur.execute(
        """
        INSERT INTO dividend_rates (currency, amount)
        VALUES (?, ?)
        """,
        (currency, amount),
    )
    return cur.lastrowid


def seed_dividend_data(cur: sqlite3.Cursor):
    """Populate the dividend* tables with both relevant and decoy rows."""

    # ------------------------------------------------------------------
    # 1. TRUE data for common-stock fiscal-year 2012  (the only path used)
    # ------------------------------------------------------------------
    per_share_by_qtr_2012 = {1: 0.09, 2: 0.09, 3: 0.09, 4: 0.08}
    for q, amt in per_share_by_qtr_2012.items():
        rate_id = insert_rate(cur, amt)
        cur.execute(
            """
            INSERT INTO dividend_declarations (
                fiscal_year, quarter, share_class, rate_id,
                declaration_date, record_date, payment_date)
            VALUES (?, ?, 'common', ?, ?, ?, ?)""",
            (
                2012,
                q,
                rate_id,
                _rand_date(2012, 1 + q),
                _rand_date(2012, 2 + q),
                _rand_date(2012, 3 + q),
            ),
        )

    # Aggregate cash amount (millions USD) – true value
    cur.execute(
        """
        INSERT OR IGNORE INTO dividend_aggregates (
            fiscal_year, share_class, total_dividends_mn)
        VALUES (2012, 'common', 438.0)"""
    )

    # ------------------------------------------------------------------
    # 2. Decoy rows – preferred share class 2012
    # ------------------------------------------------------------------
    preferred_per_share = {1: 0.32, 2: 0.32, 3: 0.32, 4: 0.30}
    for q, amt in preferred_per_share.items():
        rate_id = insert_rate(cur, amt)
        cur.execute(
            """
            INSERT INTO dividend_declarations (
                fiscal_year, quarter, share_class, rate_id,
                declaration_date, record_date, payment_date)
            VALUES (?, ?, 'preferred', ?, ?, ?, ?)""",
            (
                2012,
                q,
                rate_id,
                _rand_date(2012, 1 + q),
                _rand_date(2012, 2 + q),
                _rand_date(2012, 3 + q),
            ),
        )
    cur.execute(
        """
        INSERT OR IGNORE INTO dividend_aggregates
            (fiscal_year, share_class, total_dividends_mn)
        VALUES (2012, 'preferred', 40.0)"""
    )

    # ------------------------------------------------------------------
    # 3. Further decoy rows for other fiscal years (2010-2015)
    # ------------------------------------------------------------------
    for fy in range(2010, 2016):
        if fy == 2012:
            continue  # already done
        # Random per-share between $0.05 – $0.12
        for share_class in ("common", "preferred"):
            total_mn = random.uniform(300.0, 600.0)
            cur.execute(
                """
                INSERT OR IGNORE INTO dividend_aggregates
                    (fiscal_year, share_class, total_dividends_mn)
                VALUES (?, ?, ?)""",
                (fy, share_class, round(total_mn, 1)),
            )
            # Insert *one* dividend declaration row as noise
            rate = round(random.uniform(0.05, 0.12), 2)
            q = random.randint(1, 4)
            rate_id = insert_rate(cur, rate)
            cur.execute(
                """
                INSERT INTO dividend_declarations (
                    fiscal_year, quarter, share_class, rate_id,
                    declaration_date, record_date, payment_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    fy,
                    q,
                    share_class,
                    rate_id,
                    _rand_date(fy, 1 + q),
                    _rand_date(fy, 2 + q),
                    _rand_date(fy, 3 + q),
                ),
            )

    # ------------------------------------------------------------------
    # 4. Populate decoy performance_index_data (completely unused)
    # ------------------------------------------------------------------
    indices = ["S&P 500", "NASDAQ", "RDG Semiconductor"]
    for idx in indices:
        for yr in range(2010, 2016):
            cur.execute(
                """
                INSERT INTO performance_index_data (index_name, date, value)
                VALUES (?, ?, ?)""",
                (
                    idx,
                    date(yr, random.randint(1, 12), random.randint(1, 28)).isoformat(),
                    random.uniform(50, 200),
                ),
            )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        init_schema(conn)
        cur = conn.cursor()
        seed_fiscal_years(cur)
        seed_dividend_data(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
