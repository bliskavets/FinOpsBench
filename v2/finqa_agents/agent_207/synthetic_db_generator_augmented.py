import argparse
import random
import sqlite3
from pathlib import Path
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a *richer* SQLite database than the minimal version.  The extra tables
and rows are designed to increase the search space so that an agent has to hop
through more indirections and ignore a fair amount of distracting information
in order to obtain the figures needed for the Greenline acquisition question.

Schema (only the parts relevant for the task are documented – extra columns are
self-explanatory):

1. acquisitions
   id                INTEGER  PK
   target_name       TEXT     UNIQUE NOT NULL
   acquisition_date  TEXT
   industry          TEXT

2. acquisition_totals   -- holds the announced *aggregate* consideration
   acquisition_id    INTEGER  FK -> acquisitions.id
   currency          TEXT     -- e.g. "USD"
   amount_million    REAL     -- total price expressed in *millions*

3. payment_methods      -- how the purchase price was financed (cash, stock…)
   id                INTEGER  PK
   acquisition_id    INTEGER  FK -> acquisitions.id
   method            TEXT     -- e.g. "cash", "stock", "contingent"
   amount_million    REAL     -- portion of purchase price in millions

4. consideration_components (noise – not used by the correct plan but useful
   for distraction).  Same idea as in the minimal DB but *not* needed.

The Greenline acquisition is inserted faithfully with the figures converted to
millions (42.418 total, 6.406 cash).  Several unrelated acquisitions with
randomised data are also inserted so that naïve approaches might pick the wrong
rows.
"""

DB_FILENAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions for generating dummy (distractor) data
# ---------------------------------------------------------------------------
INDUSTRIES = [
    "Software", "FinTech", "Healthcare", "Retail", "Manufacturing",
    "Energy", "Telecom", "Media", "Aerospace", "Biotech"
]

PAYMENT_METHODS = ["cash", "stock", "debt_assumption", "contingent", "earnout"]


def _random_date(start_year=2005, end_year=2020):
    start = date(start_year, 1, 1).toordinal()
    end = date(end_year, 12, 31).toordinal()
    return date.fromordinal(random.randint(start, end)).isoformat()


def _insert_dummy_acquisition(cur, name_seed: str):
    """Insert a single dummy acquisition with randomised numbers."""
    target_name = f"{name_seed} Corp."
    cur.execute(
        """
        INSERT INTO acquisitions (target_name, acquisition_date, industry)
        VALUES (?, ?, ?)
        """,
        (target_name, _random_date(), random.choice(INDUSTRIES)),
    )
    acq_id = cur.lastrowid

    # Random total between 100 and 1000 million
    total_m = round(random.uniform(100, 1000), 3)
    cur.execute(
        """
        INSERT INTO acquisition_totals (acquisition_id, currency, amount_million)
        VALUES (?, 'USD', ?)
        """,
        (acq_id, total_m),
    )

    # Split into 2–4 payment methods whose sum roughly equals total_m
    remaining = total_m
    random.shuffle(PAYMENT_METHODS)
    methods = PAYMENT_METHODS[: random.randint(2, 4)]
    for m in methods[:-1]:
        portion = round(random.uniform(0.05, 0.6) * remaining, 3)
        remaining -= portion
        cur.execute(
            """
            INSERT INTO payment_methods (acquisition_id, method, amount_million)
            VALUES (?, ?, ?)
            """,
            (acq_id, m, portion),
        )
    # last method gets the leftover
    cur.execute(
        """
        INSERT INTO payment_methods (acquisition_id, method, amount_million)
        VALUES (?, ?, ?)
        """,
        (acq_id, methods[-1], round(remaining, 3)),
    )

    # Insert some noisy component rows (not actually needed)
    component_names = [
        "goodwill", "intangibles", "inventory", "accounts payable",
        "deferred revenue", "property_plant_equipment",
    ]
    for cname in component_names:
        cur.execute(
            """
            INSERT INTO consideration_components
                (acquisition_id, component_name, amount_million)
            VALUES (?, ?, ?)
            """,
            (acq_id, cname, round(random.uniform(-50, 300), 3)),
        )


# ---------------------------------------------------------------------------
# Main build routine (creates / overwrites the DB)
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # Drop tables if they already exist (idempotent rebuild)
    cur.executescript(
        """
        DROP TABLE IF EXISTS payment_methods;
        DROP TABLE IF EXISTS consideration_components;
        DROP TABLE IF EXISTS acquisition_totals;
        DROP TABLE IF EXISTS acquisitions;
        """
    )

    # -------------------------------------------------------------------
    # Table definitions
    # -------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id              INTEGER PRIMARY KEY,
            target_name     TEXT UNIQUE NOT NULL,
            acquisition_date TEXT,
            industry        TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE acquisition_totals (
            acquisition_id   INTEGER NOT NULL,
            currency         TEXT NOT NULL,
            amount_million   REAL NOT NULL,          -- total consideration
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE payment_methods (
            id              INTEGER PRIMARY KEY,
            acquisition_id  INTEGER NOT NULL,
            method          TEXT NOT NULL,           -- cash, stock, etc.
            amount_million  REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE consideration_components (
            id              INTEGER PRIMARY KEY,
            acquisition_id  INTEGER NOT NULL,
            component_name  TEXT NOT NULL,
            amount_million  REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        )
        """
    )

    # -------------------------------------------------------------------
    # Insert the *true* Greenline acquisition rows
    # -------------------------------------------------------------------
    cur.execute(
        """
        INSERT INTO acquisitions (target_name, acquisition_date, industry)
        VALUES ('Greenline Financial Technologies, Inc.', '2008-03-05', 'FinTech')
        """
    )
    greenline_id = cur.lastrowid

    # Totals – convert thousands (42,418) to millions (42.418)
    cur.execute(
        """
        INSERT INTO acquisition_totals (acquisition_id, currency, amount_million)
        VALUES (?, 'USD', ?)
        """,
        (greenline_id, 42.418),
    )

    # Payment breakdown – cash 6.406m, stock 5.8m, contingent 1.4m, remainder other
    payments = [
        (greenline_id, "cash", 6.406),
        (greenline_id, "stock", 5.8),
        (greenline_id, "contingent", 1.4),
        (greenline_id, "other", round(42.418 - 6.406 - 5.8 - 1.4, 3)),
    ]
    cur.executemany(
        """
        INSERT INTO payment_methods (acquisition_id, method, amount_million)
        VALUES (?, ?, ?)
        """,
        payments,
    )

    # Components (noise – not needed for correct plan)
    components = [
        (greenline_id, "cash", 6.406),
        (greenline_id, "accounts receivable", 2.139),
        (greenline_id, "amortizable intangibles", 8.33),
        (greenline_id, "goodwill", 29.405),
        (greenline_id, "deferred tax assets net", 3.41),
        (greenline_id, "other assets including investment in tradehelm", 1.429),
        (greenline_id, "accounts payable accrued expenses and deferred revenue", -8.701),
    ]
    cur.executemany(
        """
        INSERT INTO consideration_components (acquisition_id, component_name, amount_million)
        VALUES (?, ?, ?)
        """,
        components,
    )

    # -------------------------------------------------------------------
    # Insert distractor acquisitions (10–15 of them)
    # -------------------------------------------------------------------
    for i in range(random.randint(10, 15)):
        _insert_dummy_acquisition(cur, f"Dummy{i+1}")

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_FILENAME,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(exist_ok=True, parents=True)
    if db_path.exists():
        db_path.unlink()  # overwrite to start clean

    build_database(db_path)


if __name__ == "__main__":
    main()
