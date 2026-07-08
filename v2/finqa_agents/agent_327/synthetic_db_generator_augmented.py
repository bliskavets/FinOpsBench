#!/usr/bin/env python
"""synthetic_db_generator_augmented.py
------------------------------------------------
Creates an *augmented* SQLite database that encodes the information necessary
––but not *obvious*––to answer the question

    "In 2008 what was the percentage change in the unrecognized tax benefits?"

Compared with the minimal database, the augmented version
adds indirection, additional fiscal years, and several decoy tables so that an
agent must perform multiple reasoning steps (and resist distractions) to reach
the correct answer.

Schema (high-level)
===================
1. opening_unrecognized_tax_benefits
   ├ fiscal_year          INTEGER  PRIMARY KEY
   └ opening_balance_k$   INTEGER  NOT NULL           -- in thousands

2. unrecognized_tax_benefit_events
   ├ id                   INTEGER  PRIMARY KEY AUTOINCREMENT
   ├ fiscal_year          INTEGER  NOT NULL  REFERENCES opening_unrecognized_tax_benefits(fiscal_year)
   ├ event_date           TEXT     NOT NULL  -- ISO date (YYYY-MM-DD)
   ├ event_type           TEXT     NOT NULL  -- e.g. acquisition, gross_inc_prior, settlement, etc.
   └ change_k$            INTEGER  NOT NULL  -- signed amount in thousands ( + / – )

   Ending balance for a year = opening balance + Σ(change_k$).

3. pension_expense (DECOY)
4. penalties_interest  (DECOY)

Only tables (1) and (2) are required to reach the answer, but (3) & (4) make
schema exploration noisier.
"""

import argparse
import os
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import List, Tuple

# ----------------------------------------------------------------------------
# Constants – deterministic random seed so the generator is reproducible
# ----------------------------------------------------------------------------
SEED = 42
random.seed(SEED)

# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def _rand_dates_for_year(fiscal_year: int, n: int) -> List[str]:
    """Return *n* random ISO-date strings that fall within the fiscal year."""
    # choose random days between Jan-01 and Dec-31 inclusive
    start = date(fiscal_year, 1, 1).toordinal()
    end = date(fiscal_year, 12, 31).toordinal()
    return [date.fromordinal(random.randint(start, end)).isoformat() for _ in range(n)]


def _insert_decoy_events(cur: sqlite3.Cursor, fiscal_year: int) -> None:
    """Insert a random collection of decoy events that do **NOT** change the balance."""
    # These will have a zero effect so that careless agents might mis-infer balances.
    event_types = [
        "currency_fluctuation_placeholder",
        "pending_adjustment",
        "estimate_change",
    ]
    dates = _rand_dates_for_year(fiscal_year, len(event_types))
    rows = [
        (fiscal_year, d, etype, 0) for d, etype in zip(dates, event_types)
    ]
    cur.executemany(
        """
        INSERT INTO unrecognized_tax_benefit_events (
            fiscal_year, event_date, event_type, change_k$
        ) VALUES (?, ?, ?, ?);
        """,
        rows,
    )


# ----------------------------------------------------------------------------
# Core generator
# ----------------------------------------------------------------------------

def create_augmented_database(db_path: str) -> None:
    # Ensure folder exists and (re)create database
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create schema
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE opening_unrecognized_tax_benefits (
            fiscal_year         INTEGER PRIMARY KEY,
            opening_balance_k$  INTEGER NOT NULL
        );

        CREATE TABLE unrecognized_tax_benefit_events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            event_date  TEXT    NOT NULL,
            event_type  TEXT    NOT NULL,
            change_k$   INTEGER NOT NULL,
            FOREIGN KEY (fiscal_year)
                REFERENCES opening_unrecognized_tax_benefits(fiscal_year)
                ON DELETE CASCADE
        );

        /* ----------------------------- DECOY TABLES -------------------- */
        CREATE TABLE pension_expense (
            fiscal_year INTEGER,
            expense_k$  INTEGER,
            notes       TEXT
        );

        CREATE TABLE penalties_interest (
            fiscal_year    INTEGER,
            interest_k$    INTEGER,
            penalties_k$   INTEGER,
            description    TEXT
        );
        """
    )

    # ---------------------------------------------------------------------
    # Insert TRUE data for the task (2008) – numbers are in *thousands*
    # ---------------------------------------------------------------------
    cur.execute(
        "INSERT INTO opening_unrecognized_tax_benefits VALUES (?, ?);",
        (2008, 7928),
    )

    # The real component events for 2008 (values in thousands).  Dates are
    # arbitrary but valid within the year.
    event_spec: List[Tuple[str, int]] = [
        ("acquisition_ansoft",                 3525),
        ("gross_inc_prior_period",             2454),
        ("gross_dec_prior_period",            -1572),
        ("gross_inc_current_period",           2255),
        ("lapse_statute_limitations",         -1598),
        ("currency_fluctuation",               -259),
        ("settlement",                         -317),
    ]
    dates = _rand_dates_for_year(2008, len(event_spec))
    cur.executemany(
        """
        INSERT INTO unrecognized_tax_benefit_events (
            fiscal_year, event_date, event_type, change_k$
        ) VALUES (2008, ?, ?, ?);
        """,
        [(d, etype, delta) for d, (etype, delta) in zip(dates, event_spec)],
    )

    # Insert a few decoy zero-impact events for 2008 to increase noise.
    _insert_decoy_events(cur, 2008)

    # ---------------------------------------------------------------------
    # Insert additional fiscal years (noise) with plausible, randomised data
    # ---------------------------------------------------------------------
    other_years = [2006, 2007, 2009, 2010]
    for fy in other_years:
        opening = random.randint(5000, 15000)
        cur.execute(
            "INSERT INTO opening_unrecognized_tax_benefits VALUES (?, ?);",
            (fy, opening),
        )
        # Produce 3-6 random events per year whose net effect is non-zero (so
        # that balances differ year-to-year, adding complexity)
        n_events = random.randint(3, 6)
        deltas = [random.randint(-2000, 3000) for _ in range(n_events)]
        dates = _rand_dates_for_year(fy, n_events)
        event_names = [f"auto_event_{i+1}" for i in range(n_events)]
        cur.executemany(
            """
            INSERT INTO unrecognized_tax_benefit_events (
                fiscal_year, event_date, event_type, change_k$
            ) VALUES (?, ?, ?, ?);
            """,
            [(fy, d, name, delta) for d, name, delta in zip(dates, event_names, deltas)],
        )
        # Zero-impact decoy events
        _insert_decoy_events(cur, fy)

    # ------------------------------------------------------------------
    # Populate decoy tables with irrelevant but realistic-looking data
    # ------------------------------------------------------------------
    for fy in [2006, 2007, 2008, 2009, 2010]:
        cur.execute(
            "INSERT INTO pension_expense VALUES (?, ?, ?);",
            (fy, random.randint(3000, 6000), "Defined contribution expense"),
        )
        cur.execute(
            "INSERT INTO penalties_interest VALUES (?, ?, ?, ?);",
            (
                fy,
                random.randint(100, 500),
                random.randint(50, 250),
                "Interest & penalties related to uncertain tax positions",
            ),
        )

    conn.commit()
    conn.close()


# -------------------------------------------------------------------------
# CLI entry-point
# -------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic finance SQLite database." \
                    " (includes decoys and multi-step derivations)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
