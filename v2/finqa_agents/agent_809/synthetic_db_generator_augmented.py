import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta

"""
Augmented synthetic-database generator
--------------------------------------
Creates a noisy multi-acquisition ledger.  Only the SpringSoft acquisition is
relevant to the target question; the rest are distractors.
"""

SPRINGSOFT_TOTAL_ALLOCATION = 416_956_000  # USD (converted from “in thousands”)
SPRINGSOFT_GOODWILL = 247_482_000

OTHER_ACQUISITIONS = [
    (
        "QuantumChip",
        2013,
        890_000_000,
        {
            "goodwill": 412_000_000,
            "identifiable_intangibles": 250_000_000,
            "cash_paid": 200_000_000,
            "liabilities_assumed": -28_000_000,
        },
    ),
    (
        "DeepRoute",
        2014,
        135_500_000,
        {
            "goodwill": 55_000_000,
            "identifiable_intangibles": 35_000_000,
            "cash_paid": 60_000_000,
            "liabilities_assumed": -14_500_000,
        },
    ),
]

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            acquired_year INTEGER NOT NULL,
            total_purchase_allocation INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS allocation_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            amount INTEGER NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );

        -- Distractor tables -------------------------------------------------
        CREATE TABLE IF NOT EXISTS fx_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            currency TEXT NOT NULL,
            usd_rate REAL NOT NULL,
            as_of DATE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS news_headlines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            headline TEXT NOT NULL,
            published_on DATE NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def insert_acquisition(conn: sqlite3.Connection, name: str, year: int, total_alloc: int, items: dict):
    """Insert an acquisition row plus its allocation items."""
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO acquisitions (name, acquired_year, total_purchase_allocation) VALUES (?, ?, ?)",
        (name, year, total_alloc),
    )
    acq_id = cur.lastrowid
    for item_name, amount in items.items():
        cur.execute(
            "INSERT INTO allocation_items (acquisition_id, item_name, amount) VALUES (?, ?, ?)",
            (acq_id, item_name.lower(), amount),
        )
    conn.commit()
    return acq_id


def populate_irrelevant_fx_rates(conn: sqlite3.Connection):
    cur = conn.cursor()
    currencies = ["EUR", "JPY", "GBP", "CNY"]
    today = datetime.utcnow().date()
    rnd = random.Random(42)
    for cur_code in currencies:
        for i in range(5):
            rate = round(rnd.uniform(0.5, 1.5), 4)
            as_of = today - timedelta(days=30 * i)
            cur.execute(
                "INSERT INTO fx_rates (currency, usd_rate, as_of) VALUES (?, ?, ?)",
                (cur_code, rate, as_of.isoformat()),
            )
    conn.commit()


def populate_news(conn: sqlite3.Connection):
    cur = conn.cursor()
    headlines = [
        "Company completes integration plan for cost synergies",
        "Minor restructuring charges expected post-merger",
        "Regulators approve acquisition without conditions",
    ]
    cur.execute("SELECT id FROM acquisitions")
    acq_ids = [row[0] for row in cur.fetchall()]
    for acq_id in acq_ids:
        for hl in headlines:
            cur.execute(
                "INSERT INTO news_headlines (acquisition_id, headline, published_on) VALUES (?, ?, ?)",
                (acq_id, hl, datetime.utcnow().date().isoformat()),
            )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with multiple acquisitions and noise."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite file to create (overwrites if exists).",
    )
    args = parser.parse_args()

    # Overwrite existing DB for deterministic runs
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)

        # Insert the TARGET acquisition (SpringSoft)
        insert_acquisition(
            conn,
            "SpringSoft",
            2012,
            SPRINGSOFT_TOTAL_ALLOCATION,
            {
                "goodwill": SPRINGSOFT_GOODWILL,
                "identifiable_intangibles": 108_867_000,
                "cash_paid": 373_519_000,
                "fair_value_shares_follow_on_merger": 34_054_000,
                "fair_value_equity_awards": 9_383_000,
                "cash_and_other_assets": 137_222_000,
                "liabilities_assumed": -76_615_000,
            },
        )

        # Insert unrelated acquisitions (noise)
        for name, year, total_alloc, items in OTHER_ACQUISITIONS:
            insert_acquisition(conn, name, year, total_alloc, items)

        populate_irrelevant_fx_rates(conn)
        populate_news(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()