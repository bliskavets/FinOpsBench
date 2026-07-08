import argparse
import sqlite3
from random import random, randint, uniform
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py  – FIXED VERSION
===================================================
The original augmented-DB generator failed when it tried to insert a value for
column `description` into table `acquisitions`.  The failure occurs when an
*existing* SQLite file already contains an `acquisitions` table created by the
**minimal** generator (step-2) that *lacks* this column.  Because we used
`CREATE TABLE IF NOT EXISTS`, SQLite kept the old schema and the INSERT blew
up.

Fix / strategy
--------------
1. **Drop** any legacy tables that might carry the old schema before creating
   the new (richer) schema.  This guarantees we start from a clean slate every
   time the script is invoked.
2. Retain all functional logic for seeding both *noise* rows and the *target*
   PRC JV transaction.

The remainder of the file is identical to the previously supplied version apart
from the schema-reset logic.
"""

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def _drop_legacy_tables(conn: sqlite3.Connection):
    """Remove any pre-existing tables so that we can re-create them with the
    augmented schema.  Order matters because of foreign-key relationships."""
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = OFF;")  # temporarily disable
    tables = [
        "acquisition_locations",
        "ownership_changes",
        "acquisition_financials",
        "acquisitions",
    ]
    for tbl in tables:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")
    cur.execute("PRAGMA foreign_keys = ON;")
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    _drop_legacy_tables(conn)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY,
            target TEXT NOT NULL,
            announce_date TEXT NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE acquisition_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            cash_consideration_musd REAL NOT NULL,
            debt_assumed_musd REAL,
            deal_currency TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE ownership_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            percent_acquired REAL NOT NULL,
            seller TEXT,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE acquisition_locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            country TEXT,
            region TEXT,
            city TEXT,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Data seeding helpers
# ---------------------------------------------------------------------------

def _insert_acquisition(cur, target, date_str, description=""):
    cur.execute(
        """INSERT INTO acquisitions (target, announce_date, description)
               VALUES (?, ?, ?);""",
        (target, date_str, description),
    )
    return cur.lastrowid


def _insert_financials(cur, acquisition_id, cash_musd, currency="USD", debt_musd=None):
    cur.execute(
        """INSERT INTO acquisition_financials (
                 acquisition_id, cash_consideration_musd, debt_assumed_musd, deal_currency)
               VALUES (?, ?, ?, ?);""",
        (acquisition_id, cash_musd, debt_musd, currency),
    )


def _insert_ownership(cur, acquisition_id, percent_acquired, seller="Undisclosed"):
    cur.execute(
        """INSERT INTO ownership_changes (acquisition_id, percent_acquired, seller)
               VALUES (?, ?, ?);""",
        (acquisition_id, percent_acquired, seller),
    )


def _insert_location(cur, acquisition_id, country, region, city):
    cur.execute(
        """INSERT INTO acquisition_locations (acquisition_id, country, region, city)
               VALUES (?, ?, ?, ?);""",
        (acquisition_id, country, region, city),
    )

# ---------------------------------------------------------------------------
# Realistic-ish random distractors
# ---------------------------------------------------------------------------

COUNTRIES = [
    ("Brazil", "Rio de Janeiro", "Tres Rios"),
    ("USA", "Colorado", "Broomfield"),
    ("Canada", "Ontario", "Toronto"),
    ("Germany", "Bavaria", "Munich"),
    ("France", "Île-de-France", "Paris"),
]

def _random_date(year: int):
    start = datetime(year, 1, 1)
    offset = randint(0, 364)
    return (start + timedelta(days=offset)).strftime("%Y-%m-%d")


def _seed_noise_acquisitions(cur):
    """Insert several irrelevant acquisitions to create noise."""
    noise_names = [
        "Omega Composite Materials", "Stellar Aerospace Components",
        "Qingdao Beverage Can Plant JV", "Baltic Glassworks",
        "Latapack-Ball Incremental Stake", "Neuman Aluminum",
        "Helios Solar Foils", "Mediterranean Packaging Ltd.",
        "Andean Logistics Hub", "GreenForest Paper Mill"
    ]

    for name in noise_names:
        yr = randint(2008, 2011)
        date_str = _random_date(yr)
        acq_id = _insert_acquisition(cur, name, date_str, description="Synthetic noise row")
        cash = round(uniform(20.0, 250.0), 1)
        currency = "USD" if random() < 0.6 else ("EUR" if random() < 0.5 else "CNY")
        _insert_financials(cur, acq_id, cash, currency=currency)
        _insert_ownership(cur, acq_id, round(uniform(10, 100), 1))
        country, region, city = COUNTRIES[randint(0, len(COUNTRIES) - 1)]
        _insert_location(cur, acq_id, country, region, city)

# ---------------------------------------------------------------------------
# Seed canonical rows needed for the TASK answer
# ---------------------------------------------------------------------------

def _seed_target_prc_jv(cur):
    target_name = "Sanshui (Foshan) metal beverage can & end plant JV"
    announce_date = "2010-06-15"
    description = (
        "Ball Corp. acquired Jianlibao's 65% interest in the Sanshui (Foshan) JV plant, "
        "expanding its footprint in the PRC beverage can market."
    )

    acq_id = _insert_acquisition(cur, target_name, announce_date, description)
    _insert_financials(cur, acq_id, cash_musd=86.9, currency="USD", debt_musd=12.3)
    _insert_ownership(cur, acq_id, percent_acquired=65.0, seller="Guangdong Jianlibao Group Co., Ltd")
    _insert_location(cur, acq_id, country="PRC", region="Guangdong", city="Foshan (Sanshui)")

# ---------------------------------------------------------------------------
# Main seeding orchestrator
# ---------------------------------------------------------------------------

def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    _seed_noise_acquisitions(cur)
    _seed_target_prc_jv(cur)
    conn.commit()

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with richer schema and noise.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB file to create (default: synthetic_finance.db)",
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
