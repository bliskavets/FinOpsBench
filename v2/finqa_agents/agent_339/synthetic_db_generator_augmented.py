import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* database is purposely more complex than the minimal one that
was sufficient to solve the task.  Its goal is to force an agent to perform
long-chain reasoning and to navigate through several tables while being able to
ignore irrelevant / misleading information.

Schema (augmented version)
==========================
1. SecurityCategories
   id                INTEGER  PK
   name              TEXT     -- e.g. "equity securities"
   maturity_bucket   TEXT     -- textual descriptor ("<1y", "1-5y", etc.)
   asset_class       TEXT     -- equity, debt, etc.
   available_for_sale INTEGER -- 1 ⇢ AFS, 0 ⇢ otherwise

2. SecurityHoldings
   id                INTEGER  PK
   category_id       INTEGER  FK → SecurityCategories(id)
   lot_code          TEXT     -- arbitrary identifier per lot (not unique)
   acquisition_cost  REAL     -- in millions

3. SecurityValuations
   id                INTEGER  PK
   holding_id        INTEGER  FK → SecurityHoldings(id)
   valuation_date    TEXT     -- ISO date string
   fair_value        REAL     -- in millions

Only *available-for-sale* (AFS) positions are relevant to the question. The
same category might have multiple lots and each lot may have several valuation
records, but **only the most recent valuation per lot** (the one with the
latest `valuation_date`) is economically meaningful.  Tools created later will
abstract those details away, but the extra rows make direct SQL exploration
non-trivial.

Deterministic pseudo-random data are inserted so that agents cannot rely on
hard-coded row counts or positions.  A fixed seed keeps the DB reproducible.
"""


def create_schema(cur):
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS SecurityCategories(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            maturity_bucket TEXT,
            asset_class TEXT,
            available_for_sale INTEGER NOT NULL CHECK(available_for_sale IN (0,1))
        );

        CREATE TABLE IF NOT EXISTS SecurityHoldings(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            lot_code TEXT,
            acquisition_cost REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES SecurityCategories(id)
        );

        CREATE TABLE IF NOT EXISTS SecurityValuations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            holding_id INTEGER NOT NULL,
            valuation_date TEXT NOT NULL,
            fair_value REAL NOT NULL,
            FOREIGN KEY (holding_id) REFERENCES SecurityHoldings(id)
        );
        """
    )


def seed_core_data(cur):
    """Insert the true data points needed to answer the question."""
    # Create 2 relevant categories: under-1-year cash-like note + equity security
    categories = [
        ("under 1 year (current)", "<1y", "debt", 1),  # AFS
        ("equity securities", "n/a", "equity", 1),     # AFS
    ]

    cur.executemany(
        "INSERT INTO SecurityCategories(name, maturity_bucket, asset_class, available_for_sale) VALUES (?,?,?,?)",
        categories,
    )

    # Retrieve their generated IDs
    cur.execute("SELECT id, name FROM SecurityCategories WHERE available_for_sale=1")
    id_lookup = {name: cid for cid, name in cur.fetchall()}

    # Insert one lot for each of the two categories with the correct acquisition cost
    core_lots = [
        (id_lookup["under 1 year (current)"], "LOT-U1-A", 25.4),
        (id_lookup["equity securities"], "LOT-EQ-B", 0.3),
    ]
    cur.executemany(
        "INSERT INTO SecurityHoldings(category_id, lot_code, acquisition_cost) VALUES (?,?,?)",
        core_lots,
    )

    # Fetch lot IDs so that we can insert valuations
    cur.execute("SELECT id, lot_code FROM SecurityHoldings WHERE lot_code IN ('LOT-U1-A','LOT-EQ-B')")
    lot_ids = {code: lot_id for lot_id, code in cur.fetchall()}

    # Insert *several* valuation rows per lot, only the most recent matters.
    valuations = [
        # older valuations (noise)
        (lot_ids["LOT-U1-A"], "2018-04-30", 25.2),
        (lot_ids["LOT-U1-A"], "2018-05-15", 25.3),
        (lot_ids["LOT-EQ-B"], "2018-05-10", 3.4),
        # latest valuations (truth)
        (lot_ids["LOT-U1-A"], "2018-05-27", 25.4),
        (lot_ids["LOT-EQ-B"], "2018-05-27", 3.5),
    ]
    cur.executemany(
        "INSERT INTO SecurityValuations(holding_id, valuation_date, fair_value) VALUES (?,?,?)",
        valuations,
    )


def seed_distractor_data(cur, rng):
    """Insert additional securities that must be ignored for the task."""

    # Add some non-AFS categories (held-to-maturity, trading, restricted, etc.)
    distractor_categories = [
        ("corporate bonds", "1-5y", "debt", 0),
        ("municipal bonds", "5-10y", "debt", 0),
        ("agency notes", "<1y", "debt", 0),
        ("preferred equity", "n/a", "equity", 0),
    ]
    cur.executemany(
        "INSERT INTO SecurityCategories(name, maturity_bucket, asset_class, available_for_sale) VALUES (?,?,?,?)",
        distractor_categories,
    )

    # Generate random lots & valuations for those categories
    cur.execute("SELECT id FROM SecurityCategories WHERE available_for_sale=0")
    non_afs_category_ids = [row[0] for row in cur.fetchall()]

    lots = []
    for cid in non_afs_category_ids:
        for _ in range(rng.randint(1, 3)):
            lot_code = f"D{cid}-{rng.randint(100,999)}"
            cost = round(rng.uniform(5, 75), 2)
            lots.append((cid, lot_code, cost))
    cur.executemany(
        "INSERT INTO SecurityHoldings(category_id, lot_code, acquisition_cost) VALUES (?,?,?)",
        lots,
    )

    # Insert valuations (1-3 per lot, random dates and values)
    cur.execute("SELECT id FROM SecurityHoldings WHERE lot_code LIKE 'D%'")
    distractor_lot_ids = [row[0] for row in cur.fetchall()]
    valuation_rows = []
    for lid in distractor_lot_ids:
        num_vals = rng.randint(1, 3)
        base_date = rng.choice(["2018-04-15", "2018-05-01", "2018-05-20"])
        for n in range(num_vals):
            # Increment date by n days for later valuations
            date = base_date.replace("15", f"{15+n:02d}")
            fair_val = round(rng.uniform(5, 80), 2)
            valuation_rows.append((lid, date, fair_val))
    cur.executemany(
        "INSERT INTO SecurityValuations(holding_id, valuation_date, fair_value) VALUES (?,?,?)",
        valuation_rows,
    )


def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh for idempotency

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    create_schema(cur)

    # deterministic randomness
    rng = random.Random(42)

    seed_core_data(cur)
    seed_distractor_data(cur, rng)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output sqlite DB path")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
