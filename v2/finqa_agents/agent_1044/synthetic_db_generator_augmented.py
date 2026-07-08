"""Synthetic DB generator – *augmented* version.

This generator creates a deliberately more-complex schema than the minimal
variant.  The goal is to force an agent to take multiple hops (and resist a few
red-herrings) before it can obtain the two numbers necessary to compute the
percentage change.

Schema (all monetary values are **in millions of dollars**):

1. revenue_components
   ---------------------------------------------------------------
   year INTEGER   – fiscal year
   component TEXT – name of the revenue component (e.g. "net_revenue",
                     "operating_expense", "tax_expense", etc.)
   amount REAL    – monetary amount in millions (positive or negative)
   ---------------------------------------------------------------
   PRIMARY KEY (year, component)

Only *one* of the components for each year holds the answer (component ==
"net_revenue").  The rest are distractions.

Usage
-----
python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""

import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform, choice, seed

# ---------------------------------------------------------------------------
# Deterministic pseudo-randomness so the DB is always reproducible.
# ---------------------------------------------------------------------------
seed(42)

# ---------------------------------------------------------------------------
# Core data that really matter for the task (kept constant)
# ---------------------------------------------------------------------------
TRUE_NET_REVENUES = {
    2015: 5829.0,
    2016: 6179.0,
}

# Years we will sprinkle around for extra noise/distraction.
DECOY_YEARS = [2013, 2014, 2017, 2018]

# Component templates used to generate decoy rows.
DECOY_COMPONENTS = [
    "operating_revenue",
    "operating_expense",
    "tax_expense",
    "impairment_charge",
    "interest_income",
    "interest_expense",
    "preferred_dividends",
]


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_components (
            year INTEGER NOT NULL,
            component TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (year, component)
        );
        """
    )
    conn.commit()


def insert_true_rows(conn: sqlite3.Connection):
    """Insert the rows that are *actually* needed to solve the task."""
    cur = conn.cursor()
    rows = [
        (year, "net_revenue", amount) for year, amount in TRUE_NET_REVENUES.items()
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO revenue_components (year, component, amount_millions) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def insert_decoy_rows(conn: sqlite3.Connection):
    """Insert plenty of irrelevant rows so that the path to the answer is *not* trivial."""
    cur = conn.cursor()

    # For true years (2015, 2016) we add a few misleading components.
    for year in TRUE_NET_REVENUES:
        for comp in DECOY_COMPONENTS:
            # Generate a plausible but useless amount.
            amount = round(uniform(-500.0, 500.0), 2)
            cur.execute(
                "INSERT OR REPLACE INTO revenue_components (year, component, amount_millions) VALUES (?, ?, ?);",
                (year, comp, amount),
            )

    # For decoy years we add *all* components including a fake net_revenue.
    for year in DECOY_YEARS:
        # Fake net revenue – make it close but not equal.
        fake_net = round(TRUE_NET_REVENUES[2015] + uniform(-800, 800), 2)
        cur.execute(
            "INSERT OR REPLACE INTO revenue_components (year, component, amount_millions) VALUES (?, ?, ?);",
            (year, "net_revenue", fake_net),
        )
        for comp in DECOY_COMPONENTS:
            amount = round(uniform(-600.0, 700.0), 2)
            cur.execute(
                "INSERT OR REPLACE INTO revenue_components (year, component, amount_millions) VALUES (?, ?, ?);",
                (year, comp, amount),
            )

    conn.commit()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file to generate (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        build_schema(conn)
        insert_true_rows(conn)
        insert_decoy_rows(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
