import argparse
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Generates a *richer* SQLite database than the minimal version.  The extra
structure/data are purely for additional realism and to increase the reasoning
hops an agent must perform, yet the essential information to answer the sample
question remains intact.

Schema (overview)
=================
1. ratings_metadata
   id           INTEGER PRIMARY KEY
   rating_label TEXT UNIQUE                -- e.g. "bb+/ba1 to b-/b3"
   min_scale    TEXT                       -- helper columns, mostly noise
   max_scale    TEXT
   is_junk      INTEGER NOT NULL           -- 1 = below IG, 0 = investment-grade

2. products
   id           INTEGER PRIMARY KEY
   product_name TEXT UNIQUE                -- e.g. "derivative_receivable"

3. exposures
   id           INTEGER PRIMARY KEY
   product_id   INTEGER NOT NULL REFERENCES products(id)
   rating_id    INTEGER NOT NULL REFERENCES ratings_metadata(id)
   fiscal_year  INTEGER NOT NULL           -- 2016-2020 added for noise
   pct_of_total REAL    NOT NULL           -- percentage share (whole number)

Only the subset where product_name = "derivative_receivable" AND fiscal_year =
2017 is relevant for the target question.

Additional irrelevant rows are inserted to make the environment non-trivial:
 • Multiple other products ("corporate_loans", "bond_investments", …) with
   their own exposure distributions.
 • Data for fiscal years 2016, 2018, 2019, 2020.
"""

###############################################################################
# Data to populate the DB                                                     #
###############################################################################

RATING_BUCKETS: List[Tuple[str, int]] = [
    ("aaa/aaa to aa-/aa3", 0),   # investment-grade
    ("a+/a1 to a-/a3", 0),        # investment-grade
    ("bbb+/baa1 to bbb-/baa3", 0), # investment-grade (lowest IG)
    ("bb+/ba1 to b-/b3", 1),      # junk
    ("ccc+/caa1 and below", 1),   # junk
    ("d / default", 1),           # extra noise bucket, treated as junk
]

PRODUCTS: List[str] = [
    "derivative_receivable",   # the ONLY product relevant to the question
    "corporate_loans",         # noise
    "bond_investments",        # noise
]

# Exposure distributions for DERIVATIVE RECEIVABLES -------------------------
EXPOSURE_DERIVATIVE_RECEIVABLE_2017 = {
    "aaa/aaa to aa-/aa3": 29,
    "a+/a1 to a-/a3": 17,
    "bbb+/baa1 to bbb-/baa3": 34,
    "bb+/ba1 to b-/b3": 18,
    "ccc+/caa1 and below": 2,
    "d / default": 0,
}

# For other years we invent data that *do not* impact the answer.
EXPOSURE_DERIVATIVE_RECEIVABLE_OTHER = {
    2016: {
        "aaa/aaa to aa-/aa3": 28,
        "a+/a1 to a-/a3": 18,
        "bbb+/baa1 to bbb-/baa3": 33,
        "bb+/ba1 to b-/b3": 19,
        "ccc+/caa1 and below": 2,
        "d / default": 0,
    },
    2018: {
        "aaa/aaa to aa-/aa3": 31,
        "a+/a1 to a-/a3": 19,
        "bbb+/baa1 to bbb-/baa3": 32,
        "bb+/ba1 to b-/b3": 16,
        "ccc+/caa1 and below": 2,
        "d / default": 0,
    },
    2019: {},  # leave blank intentionally
    2020: {},
}

# Generic helper to create a flat exposure row list --------------------------

def _build_exposure_rows(rating_label_to_id: dict, product_id: int) -> List[Tuple[int, int, int, float]]:
    """Create (product_id, rating_id, year, pct) tuples for derivative receivables."""
    rows: List[Tuple[int, int, int, float]] = []

    # 2017 specific distribution
    for r_label, pct in EXPOSURE_DERIVATIVE_RECEIVABLE_2017.items():
        rows.append((product_id, rating_label_to_id[r_label], 2017, pct))

    # Other years (noise)
    for yr, dist in EXPOSURE_DERIVATIVE_RECEIVABLE_OTHER.items():
        for r_label, pct in dist.items():
            rows.append((product_id, rating_label_to_id[r_label], yr, pct))

    return rows

###############################################################################
# DB construction                                                             #
###############################################################################

def build_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop existing tables if present for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS exposures;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS ratings_metadata;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE ratings_metadata (
            id            INTEGER PRIMARY KEY,
            rating_label  TEXT UNIQUE NOT NULL,
            min_scale     TEXT,
            max_scale     TEXT,
            is_junk       INTEGER NOT NULL CHECK (is_junk IN (0,1))
        );

        CREATE TABLE products (
            id            INTEGER PRIMARY KEY,
            product_name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE exposures (
            id            INTEGER PRIMARY KEY,
            product_id    INTEGER NOT NULL REFERENCES products(id),
            rating_id     INTEGER NOT NULL REFERENCES ratings_metadata(id),
            fiscal_year   INTEGER NOT NULL,
            pct_of_total  REAL    NOT NULL
        );
        """
    )

    # Insert rating buckets metadata
    cur.executemany(
        "INSERT INTO ratings_metadata (rating_label, is_junk) VALUES (?, ?)",
        RATING_BUCKETS,
    )

    # Map rating label -> id for FK lookups
    cur.execute("SELECT id, rating_label FROM ratings_metadata")
    rating_label_to_id = {label: rid for rid, label in cur.fetchall()}

    # Insert products
    cur.executemany("INSERT INTO products (product_name) VALUES (?)", [(p,) for p in PRODUCTS])

    cur.execute("SELECT id, product_name FROM products")
    product_name_to_id = {name: pid for pid, name in cur.fetchall()}

    # Create exposure rows for derivative receivable (target product)
    rows = _build_exposure_rows(rating_label_to_id, product_name_to_id["derivative_receivable"])

    # Add some noisy exposures for other products (simple equal split)
    for product in ("corporate_loans", "bond_investments"):
        pid = product_name_to_id[product]
        for year in (2016, 2017, 2018, 2019, 2020):
            for r_label in rating_label_to_id.keys():
                # Random-ish but deterministic percentage allocation that always sums <100 to avoid
                # accidental correlations.  We simply allocate 5% to every bucket for noise.
                rows.append((pid, rating_label_to_id[r_label], year, 5.0))

    # Bulk insert exposures
    cur.executemany(
        "INSERT INTO exposures (product_id, rating_id, fiscal_year, pct_of_total) VALUES (?, ?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI Entrypoint                                                              #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
