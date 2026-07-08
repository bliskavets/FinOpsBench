import argparse
import os
import sqlite3
from typing import List, Tuple

"""
This augmented database generator introduces a richer schema intended to make the
query path to the final answer longer (and therefore harder for an agent that
only has access to high-level tools).

Schema overview
---------------
1. categories
   - category_id INTEGER PRIMARY KEY
   - name TEXT UNIQUE NOT NULL

   Example rows: "scheduled maturity", "aggregate totals", "pro-forma maturity",
   "non-recourse debt".

2. maturities
   - maturity_id INTEGER PRIMARY KEY
   - label TEXT NOT NULL        -- e.g. "2011", "2011_proforma", "total maturities"
   - amount INTEGER NOT NULL    -- stored in whole dollars
   - category_id INTEGER NOT NULL REFERENCES categories(category_id)

   Only rows whose *category* is "scheduled maturity" or "aggregate totals"
   are required to answer the target question. Additional rows are inserted
   as noise / decoys for agentic exploration.
"""

###############################################################
#                       RAW DATA BLOCK                       #
###############################################################

# (name) rows for the *categories* table
CATEGORY_NAMES: List[str] = [
    "scheduled maturity",   # canonical scheduled debt maturities
    "aggregate totals",     # holds the grand total across years
    "pro-forma maturity",   # hypothetical scenario maturities (decoy)
    "non-recourse debt",    # another decoy category unrelated to the task
]

# Scheduled maturities — the figures that matter for the real answer
SCHEDULED_MATURITIES: List[Tuple[str, int]] = [
    ("2007", 130_206),
    ("2008", 33_117),
    ("2009", 372_725),
    ("2010", 265_915),
    ("2011", 273_761),
    ("thereafter", 1_261_265),
]

# Grand total row (needed for the denominator in the percentage calculation)
AGGREGATE_TOTALS: List[Tuple[str, int]] = [
    ("total maturities", 2_336_989),
]

# Decoy rows intended to mislead unsophisticated agents
PROFORMA_MATURITIES: List[Tuple[str, int]] = [
    ("2007_proforma", 120_000),
    ("2008_proforma", 45_000),
    ("2009_proforma", 390_000),
    ("2010_proforma", 280_000),
    ("2011_proforma", 300_000),
    ("thereafter_proforma", 1_100_000),
]

NON_RECOURSE_DEBT: List[Tuple[str, int]] = [
    ("tranche_a", 500_000),
    ("tranche_b", 250_000),
]

###############################################################
#                       BUILD FUNCTIONS                       #
###############################################################

def _prepare_schema(cur: sqlite3.Cursor) -> None:
    """Create tables *categories* and *maturities* with the relationships."""
    cur.execute(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE maturities (
            maturity_id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL,
            amount INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );
        """
    )


def _insert_categories(cur: sqlite3.Cursor) -> None:
    cur.executemany(
        "INSERT INTO categories (name) VALUES (?);",
        [(name,) for name in CATEGORY_NAMES],
    )


def _get_category_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT category_id FROM categories WHERE name = ?;", (name,))
    row = cur.fetchone()
    if not row:
        raise ValueError(f"Category '{name}' not found while populating database.")
    return row[0]


def _insert_maturities(cur: sqlite3.Cursor, data: List[Tuple[str, int]], category: str) -> None:
    category_id = _get_category_id(cur, category)
    cur.executemany(
        "INSERT INTO maturities (label, amount, category_id) VALUES (?, ?, ?);",
        [(label, amount, category_id) for label, amount in data],
    )


def build_augmented_database(path: str) -> None:
    # Remove previous file if it exists to avoid stale data issues
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. schema
    _prepare_schema(cur)

    # 2. categories
    _insert_categories(cur)

    # 3. core data that answers rely on
    _insert_maturities(cur, SCHEDULED_MATURITIES, "scheduled maturity")
    _insert_maturities(cur, AGGREGATE_TOTALS, "aggregate totals")

    # 4. decoy data (adds complexity, not required for answer)
    _insert_maturities(cur, PROFORMA_MATURITIES, "pro-forma maturity")
    _insert_maturities(cur, NON_RECOURSE_DEBT, "non-recourse debt")

    conn.commit()
    conn.close()


###############################################################
#                         ENTRYPOINT                          #
###############################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored.")
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
