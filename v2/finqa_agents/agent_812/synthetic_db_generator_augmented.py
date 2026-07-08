import argparse
import sqlite3
from pathlib import Path
from datetime import date, timedelta
import random

"""
Corrected synthetic_db_generator_augmented.py
--------------------------------------------
The previous version failed when the minimal database (created in an
earlier step) already existed.  In that situation the old `redemptions`
table lacked the `fund_id` column that the augmented schema expects,
which led to an *OperationalError* on INSERT.

Fixes implemented:
1.   The script now **drops** the three core tables (in dependency order)
     if they already exist so that the fresh, augmented schema is always
     used.
2.   The overall logic and data-generation remain unchanged.

Running this script is therefore idempotent and safe whether or not a
previous minimal database is present.
"""

################################################################################
# Helper functions
################################################################################

def connect(db_path: str) -> sqlite3.Connection:
    """Create the SQLite connection (with FK enforcement) and ensure path."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def drop_existing_tables(conn: sqlite3.Connection):
    """Remove outdated tables from the minimal DB so we can recreate them."""
    cur = conn.cursor()

    # Drop in order of FK dependencies: redemptions -> holdings -> funds
    cur.execute("DROP TABLE IF EXISTS redemptions;")
    cur.execute("DROP TABLE IF EXISTS holdings;")
    cur.execute("DROP TABLE IF EXISTS funds;")
    conn.commit()


def init_schema(conn: sqlite3.Connection):
    """Create the augmented schema after cleaning out any legacy tables."""
    drop_existing_tables(conn)

    cur = conn.cursor()

    # 1️⃣  Funds master table
    cur.execute(
        """
        CREATE TABLE funds (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            fund_type  TEXT NOT NULL
        );
        """
    )

    # 2️⃣  Holdings (quarter-end fair values)
    cur.execute(
        """
        CREATE TABLE holdings (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            fund_id             INTEGER NOT NULL REFERENCES funds(id) ON DELETE CASCADE,
            report_date         TEXT    NOT NULL,  -- ISO YYYY-MM-DD
            fair_value_million  REAL    NOT NULL
        );
        """
    )

    # 3️⃣  Redemptions (annual totals)
    cur.execute(
        """
        CREATE TABLE redemptions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fund_id         INTEGER NOT NULL REFERENCES funds(id) ON DELETE CASCADE,
            year_end        INTEGER NOT NULL,
            amount_billion  REAL    NOT NULL
        );
        """
    )

    conn.commit()

################################################################################
# Data-population helpers
################################################################################

def add_fund(cur: sqlite3.Cursor, name: str, fund_type: str) -> int:
    cur.execute("INSERT INTO funds (name, fund_type) VALUES (?, ?);", (name, fund_type))
    return cur.lastrowid


def populate_core_data(conn: sqlite3.Connection):
    """Insert the *essential* data used to answer the target question."""
    cur = conn.cursor()

    # The hedge fund that matters
    hedge_master_id = add_fund(cur, "Hedge Master Fund", "hedge")

    # Fair value as of 2012-12-31 (in millions USD)
    cur.execute(
        """
        INSERT INTO holdings (fund_id, report_date, fair_value_million)
        VALUES (?, ?, ?);
        """,
        (hedge_master_id, "2012-12-31", 2167.0),
    )

    # Redemption during FY 2012 (in billions USD)
    cur.execute(
        """
        INSERT INTO redemptions (fund_id, year_end, amount_billion)
        VALUES (?, ?, ?);
        """,
        (hedge_master_id, 2012, 1.06),
    )

    conn.commit()


def populate_distractor_data(conn: sqlite3.Connection, seed: int = 42):
    """Insert lots of irrelevant synthetic data to increase search space."""
    rng = random.Random(seed)
    cur = conn.cursor()

    # Extra (mostly irrelevant) funds
    fund_defs = [
        ("Private Equity Global", "private_equity"),
        ("Credit Opportunities", "credit"),
        ("Real Estate Income", "real_estate"),
        ("Infrastructure Growth", "infrastructure"),
        ("Multi-Strategy Hedge", "hedge"),  # another hedge fund (decoy)
    ]

    for name, ftype in fund_defs:
        fid = add_fund(cur, name, ftype)

        # Quarterly holdings over ~10 years
        start = date(2008, 12, 31)
        for q in range(0, 10 * 4):
            rpt = start + timedelta(days=90 * q)
            val = rng.uniform(500, 10000)  # random fair value (millions USD)
            cur.execute(
                "INSERT INTO holdings (fund_id, report_date, fair_value_million) VALUES (?,?,?);",
                (fid, rpt.isoformat(), round(val, 2)),
            )

        # Random redemptions
        years = [2009 + i for i in range(rng.randint(1, 10))]
        for y in years:
            amt = rng.uniform(0.1, 2.0)  # billions USD
            cur.execute(
                "INSERT INTO redemptions (fund_id, year_end, amount_billion) VALUES (?,?,?);",
                (fid, y, round(amt, 3)),
            )

    conn.commit()

################################################################################
# CLI entry-point
################################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",  # keep same filename for downstream code
        help="Path to the SQLite DB to create/overwrite.",
    )
    args = parser.parse_args()

    conn = connect(args.output)
    init_schema(conn)
    populate_core_data(conn)
    populate_distractor_data(conn)
    conn.close()


if __name__ == "__main__":
    main()
