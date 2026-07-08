#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

This *augmented* generator creates a significantly richer SQLite database than
its minimal predecessor.  The goal is to introduce additional tables and
relations that make the logical path to the relevant AFUDC figures longer, thus
raising the difficulty for autonomous agents that will later attempt to answer
financial‐domain questions using the provided tool layer.

Schema (augmented)
------------------
1.  years
        id          INTEGER PRIMARY KEY AUTOINCREMENT
        year        INTEGER UNIQUE NOT NULL            -- e.g. 2016

2.  metrics
        id          INTEGER PRIMARY KEY AUTOINCREMENT
        name        TEXT    UNIQUE NOT NULL            -- exact metric identifier
        category    TEXT                     NOT NULL  -- 'afudc', 'tax', etc.

3.  afudc_amounts
        id          INTEGER PRIMARY KEY AUTOINCREMENT
        year_id     INTEGER NOT NULL  REFERENCES years(id)
        metric_id   INTEGER NOT NULL  REFERENCES metrics(id)
        amount      REAL    NOT NULL                    -- dollar amount (in millions)
        currency    TEXT    NOT NULL DEFAULT 'USD'

4.  environmental_reserves      -- completely IRRELEVANT to the target question
        id          INTEGER PRIMARY KEY AUTOINCREMENT
        year_id     INTEGER NOT NULL  REFERENCES years(id)
        description TEXT
        reserve     REAL    NOT NULL

5.  derivative_positions        -- another decoy table
        id          INTEGER PRIMARY KEY AUTOINCREMENT
        as_of       TEXT    NOT NULL  -- ISO date string
        position    REAL    NOT NULL
        counterparty TEXT   NOT NULL

Only the AFUDC figures contained in the original scenario need to be *correct*;
all other rows are synthetic decoys that serve to confuse naive exploration
strategies.

Run with
--------
    python synthetic_db_generator_augmented.py --output synthetic_finance.db
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Canonical AFUDC numbers derived from the scenario (in millions)
# ---------------------------------------------------------------------------
AFUDC_CANONICAL = {
    2017: {"allowance_for_other_funds": 19.0, "allowance_for_borrowed_funds": 8.0},
    2016: {"allowance_for_other_funds": 15.0, "allowance_for_borrowed_funds": 6.0},
    2015: {"allowance_for_other_funds": 13.0, "allowance_for_borrowed_funds": 8.0},
}

# Additional metrics that *do not* matter for the question but will populate
# the database so that agents must pick the correct ones.
DECOY_METRICS = [
    "allowance_for_equity_funds",
    "interest_capitalized",
    "afudc_equivalent_cost",
    "construction_overheads_capitalized",
]

# Years for which we will fabricate useless decoy data.
EXTRA_YEARS = [2013, 2014, 2018, 2019, 2020]

_RANDOM_SEED = 42  # ensure reproducibility of decoy numbers

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def drop_all_tables(cur: sqlite3.Cursor) -> None:
    """Remove any existing tables so that re‐running the generator is idempotent."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS derivative_positions;
        DROP TABLE IF EXISTS environmental_reserves;
        DROP TABLE IF EXISTS afudc_amounts;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS years;
        """
    )


def create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables defined in the *Schema* section above."""
    cur.executescript(
        """
        CREATE TABLE years (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            category    TEXT NOT NULL
        );

        CREATE TABLE afudc_amounts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id     INTEGER NOT NULL REFERENCES years(id),
            metric_id   INTEGER NOT NULL REFERENCES metrics(id),
            amount      REAL    NOT NULL,
            currency    TEXT    NOT NULL DEFAULT 'USD',
            UNIQUE(year_id, metric_id)
        );

        /* Completely irrelevant (decoy) tables */
        CREATE TABLE environmental_reserves (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id     INTEGER NOT NULL REFERENCES years(id),
            description TEXT,
            reserve     REAL NOT NULL
        );

        CREATE TABLE derivative_positions (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of        TEXT NOT NULL,
            position     REAL NOT NULL,
            counterparty TEXT NOT NULL
        );
        """
    )


def populate_dimension_tables(cur: sqlite3.Cursor) -> None:
    """Insert distinct years and metrics into their respective dimension tables."""
    # Collate all years we are going to mention anywhere in the DB.
    all_years = sorted(set(list(AFUDC_CANONICAL.keys()) + EXTRA_YEARS))
    cur.executemany("INSERT INTO years (year) VALUES (?);", [(y,) for y in all_years])

    # AFUDC metrics (both canonical and decoy)
    afudc_metric_rows = [(name, "afudc") for name in list(AFUDC_CANONICAL[2015].keys()) + DECOY_METRICS]
    cur.executemany("INSERT INTO metrics (name, category) VALUES (?, ?);", afudc_metric_rows)

    # Some decoy metrics in other categories (tax, environmental, etc.)
    other_metrics = [
        ("deferred_tax_liability", "tax"),
        ("environmental_remediation_accrual", "environmental"),
        ("interest_rate_swap_notional", "derivative"),
    ]
    cur.executemany("INSERT INTO metrics (name, category) VALUES (?, ?);", other_metrics)


def get_year_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM years WHERE year = ?;", (year,))
    return cur.fetchone()[0]


def get_metric_id(cur: sqlite3.Cursor, metric_name: str) -> int:
    cur.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
    return cur.fetchone()[0]


def populate_afudc_amounts(cur: sqlite3.Cursor) -> None:
    """Insert both canonical and decoy AFUDC rows."""
    random.seed(_RANDOM_SEED)

    # First, the ground‐truth canonical rows.
    for yr, metrics in AFUDC_CANONICAL.items():
        yr_id = get_year_id(cur, yr)
        for m_name, amt in metrics.items():
            m_id = get_metric_id(cur, m_name)
            cur.execute(
                "INSERT INTO afudc_amounts (year_id, metric_id, amount) VALUES (?, ?, ?);",
                (yr_id, m_id, amt),
            )

    # Next, fabricate lots of irrelevant AFUDC rows (both for canonical and decoy metrics)
    all_metrics = [row[0] for row in cur.execute("SELECT name FROM metrics WHERE category = 'afudc';").fetchall()]

    for yr in EXTRA_YEARS:  # years that are entirely irrelevant
        yr_id = get_year_id(cur, yr)
        for m_name in all_metrics:
            m_id = get_metric_id(cur, m_name)
            fake_amount = round(random.uniform(5, 25), 2)
            cur.execute(
                "INSERT INTO afudc_amounts (year_id, metric_id, amount) VALUES (?, ?, ?);",
                (yr_id, m_id, fake_amount),
            )

    # Also create irrelevant rows for canonical years but for *decoy* metrics only
    for yr in AFUDC_CANONICAL.keys():
        yr_id = get_year_id(cur, yr)
        for m_name in DECOY_METRICS:  # decoy only, canonical already inserted
            m_id = get_metric_id(cur, m_name)
            fake_amount = round(random.uniform(5, 25), 2)
            cur.execute(
                "INSERT INTO afudc_amounts (year_id, metric_id, amount) VALUES (?, ?, ?);",
                (yr_id, m_id, fake_amount),
            )


def populate_decoy_tables(cur: sqlite3.Cursor) -> None:
    """Fill the environmental_reserves and derivative_positions tables with junk."""
    random.seed(_RANDOM_SEED + 1)

    # environmental_reserves
    env_metric_id = get_metric_id(cur, "environmental_remediation_accrual")
    for yr in sorted(set(list(AFUDC_CANONICAL.keys()) + EXTRA_YEARS)):
        yr_id = get_year_id(cur, yr)
        reserve = round(random.uniform(0.5, 10.0), 2)
        cur.execute(
            "INSERT INTO environmental_reserves (year_id, description, reserve) VALUES (?, ?, ?);",
            (
                yr_id,
                "Synthetic accrual for demo purposes",  # description text
                reserve,
            ),
        )

    # derivative_positions (no dependency on years table for variety)
    for i in range(20):
        cur.execute(
            "INSERT INTO derivative_positions (as_of, position, counterparty) VALUES (?, ?, ?);",
            (
                f"202{random.randint(0,2)}-0{random.randint(1,9)}-15",
                round(random.uniform(-50.0, 50.0), 2),
                random.choice(["GS", "JPM", "CITI", "BNP"]),
            ),
        )

# ---------------------------------------------------------------------------
# Main entry‐point
# ---------------------------------------------------------------------------

def create_database(path: Path) -> None:
    """Create and fully populate the augmented SQLite database."""
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()
        drop_all_tables(cur)
        create_schema(cur)
        populate_dimension_tables(cur)
        populate_afudc_amounts(cur)
        populate_decoy_tables(cur)
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with richer schema and decoys.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    create_database(db_path)
    print(f"[synthetic_db_generator_augmented] Database successfully created at: {db_path}")


if __name__ == "__main__":
    main()
