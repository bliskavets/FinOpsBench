import argparse
import os
import sqlite3
import random
from datetime import datetime

"""
synthetic_db_generator_augmented.py
----------------------------------
This script produces a *richer* synthetic SQLite database than the minimal
version.  The additional schema complexity and irrelevant (distractor) data
are meant to increase the difficulty for an autonomous agent that must
navigate the environment exclusively through high-level tools.

Key design choices:
1.  Two–step data path to obtain the required commitment amounts.
    •  commitment_base  – base amounts (in $ billions).
    •  commitment_adjustments – positive / negative add-ons applied to each
       base record.  The *effective* commitment amount is the sum of the base
       amount and all of its adjustments.
2.  Category indirection.  Each base record references a category ID.  Only
    the category named "Wholesale Lending" is relevant to the target query;
    other categories are injected as noise.
3.  Extra tables (fx_rates, macro_scenarios) and extra rows inside the core
    tables act purely as distractors—they are never needed for the correct
    plan but may tempt a less careful agent into dead-ends.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def build_schema(cur: sqlite3.Cursor):
    """Create all tables used in the augmented environment."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS categories;
        DROP TABLE IF EXISTS commitment_base;
        DROP TABLE IF EXISTS commitment_adjustments;
        DROP TABLE IF EXISTS fx_rates;
        DROP TABLE IF EXISTS macro_scenarios;

        CREATE TABLE categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE commitment_base (
            id INTEGER PRIMARY KEY,
            category_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            base_amount_billion REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE commitment_adjustments (
            id INTEGER PRIMARY KEY,
            base_id INTEGER NOT NULL,
            adjustment_type TEXT NOT NULL,
            adjustment_value_billion REAL NOT NULL,
            FOREIGN KEY (base_id) REFERENCES commitment_base(id)
        );

        /* Completely irrelevant but realistic looking tables */
        CREATE TABLE fx_rates (
            currency TEXT PRIMARY KEY,
            rate_to_usd REAL,
            as_of DATE
        );

        CREATE TABLE macro_scenarios (
            id INTEGER PRIMARY KEY,
            scenario_name TEXT,
            gdp_growth REAL,
            unemployment REAL,
            notes TEXT
        );
        """
    )


def populate_reference(cur: sqlite3.Cursor):
    """Insert reference/distractor data (categories, FX, macro scenarios)."""
    categories = [
        (1, "Wholesale Lending"),
        (2, "Retail Lending"),
        (3, "Asset Management"),
        (4, "Corporate Treasury")
    ]
    cur.executemany("INSERT INTO categories VALUES (?, ?)", categories)

    # FX rates – entirely irrelevant
    fx_data = [
        ("EUR", 1.08, "2023-12-31"),
        ("JPY", 0.0071, "2023-12-31"),
        ("GBP", 1.25, "2023-12-31")
    ]
    cur.executemany("INSERT INTO fx_rates VALUES (?, ?, ?)", fx_data)

    # Macro scenarios – also irrelevant
    scenarios = [
        (1, "Base", 2.0, 4.5, "Baseline economic outlook"),
        (2, "Adverse", -3.0, 8.5, "Severe recession"),
        (3, "Severely Adverse", -6.0, 12.0, "Global financial crisis 2.0")
    ]
    cur.executemany("INSERT INTO macro_scenarios VALUES (?, ?, ?, ?, ?)", scenarios)


def populate_commitment_data(cur: sqlite3.Cursor):
    """Insert *both* relevant and irrelevant commitment data."""
    # ------------------------
    # Relevant records first
    # ------------------------
    # Base amounts (billions)
    base_records = [
        # id, category_id, year, base_amount_billion
        (100, 1, 2010, 340.0),   # Wholesale Lending 2010 (base)
        (101, 1, 2009, 345.0)    # Wholesale Lending 2009 (base)
    ]

    # Irrelevant bases (noise)
    next_id = 102
    for cat_id in [2, 3, 4]:
        for yr in [2008, 2009, 2010, 2011]:
            amount = round(random.uniform(50, 500), 1)
            base_records.append((next_id, cat_id, yr, amount))
            next_id += 1

    cur.executemany("INSERT INTO commitment_base VALUES (?, ?, ?, ?)", base_records)

    # Adjustments: the effective amount = base + sum(adj)
    adjustment_records = [
        # id, base_id, adjustment_type, adjustment_value_billion
        (200, 100, "AccountingAdjustment", 6.1),   # 2010 => 340.0 + 6.1 = 346.1
        (201, 101, "AccountingAdjustment", 2.2)    # 2009 => 345.0 + 2.2 = 347.2
    ]

    # Irrelevant adjustments (noise)
    adj_id = 202
    for base_id in range(102, next_id):
        for _ in range(random.randint(0, 2)):
            val = round(random.uniform(-5, 5), 1)
            adjustment_records.append((adj_id, base_id, "NoiseAdj", val))
            adj_id += 1

    cur.executemany("INSERT INTO commitment_adjustments VALUES (?, ?, ?, ?)", adjustment_records)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    build_schema(cur)
    populate_reference(cur)
    populate_commitment_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database"
    )
    args = parser.parse_args()

    start = datetime.now()
    build_database(args.output)
    elapsed = (datetime.now() - start).total_seconds()
    print(f"Augmented synthetic database created at {args.output} in {elapsed:.2f}s")


if __name__ == "__main__":
    main()
