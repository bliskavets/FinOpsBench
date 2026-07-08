"""synthetic_db_generator_augmented.py

Augmented synthetic database generator for the *annual-amortisation* task.
Compared with the base generator, the new schema introduces a realistic
normalised model with multiple tables and additional, **irrelevant** rows so
that tool-using agents must follow a longer reasoning chain (and cannot rely
on a single obvious query).

The *correct* answer must still be derivable from the data but now requires:
1. Joining `intangibles` with `intangible_categories` to identify the two
   target categories ("customer_related" & "network_location").
2. Aggregating *all* records that belong to those categories **across several
   acquisitions**.
3. Determining the applicable amortisation period which is the **maximum**
   `years` value for each category, in line with the wording “… amortised on a
   straight-line basis over periods of **up to** 20 years”.

False trails: we add extra categories (software, trademark, etc.) and several
intangibles with differing periods and amounts that are NOT relevant to the
asked computation, making the environment materially harder for naïve agents.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

###############################################################################
# Constants & seed data
###############################################################################

_DB_ALIAS_ENV = "SYNTHETIC_DB_PATH"
_DEFAULT_DB = "synthetic_data_augmented.db"

# ---------------------------------------------------------------------------
# Master data – acquisitions (mostly flavour / join fodder)
# ---------------------------------------------------------------------------
ACQUISITIONS = [
    ("MX_MAIN", "2012-09-27", "Mexico – main tranche (279 sites)"),
    ("MX_SECONDARY", "2012-12-14", "Mexico – secondary tranche (188 sites)"),
    ("BR_SMALL", "2013-01-15", "Brazil – small urban rooftop portfolio"),
]

# ---------------------------------------------------------------------------
# Dimension table – intangible categories
# ---------------------------------------------------------------------------
INTANGIBLE_CATEGORIES = [
    (1, "customer_related"),
    (2, "network_location"),
    (3, "software"),            # irrelevant
    (4, "customer_contracts"),   # irrelevant (sounds similar – red herring)
    (5, "trademark"),            # irrelevant
]

# ---------------------------------------------------------------------------
# Fact table – individual intangible assets recognised per acquisition
# (amounts expressed in *millions* of USD)
# ---------------------------------------------------------------------------
INTANGIBLES = [
    # ─────────────────────────────────────────────────────────────────────
    #   id   acq_id         cat_id   amount  years
    # ─────────────────────────────────────────────────────────────────────
    (1,  "MX_MAIN",      1,       50.0,   20),  # customer_related
    (2,  "MX_MAIN",      2,       30.0,   20),  # network_location

    # Secondary MX acquisition
    (3,  "MX_SECONDARY", 1,       25.0,   20),
    (4,  "MX_SECONDARY", 2,       22.7,   20),

    # Additional network items with a *shorter* amortisation period –
    # should be ignored when determining the "up to" period but included
    # in amount aggregation (agent must pick *max* period = 20 yrs).
    (5,  "MX_MAIN",      2,       20.0,   15),

    # ─────── Noise / distractors (not part of the required categories) ──────
    (6,  "BR_SMALL",     3,       12.0,   5),   # software
    (7,  "BR_SMALL",     4,        5.0,   10),  # customer_contracts
    (8,  "BR_SMALL",     5,        7.0,   15),  # trademark
]

###############################################################################
# Database builder
###############################################################################

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables required by the augmented scenario."""

    # acquisition master
    cur.execute(
        """
        CREATE TABLE acquisitions (
            acquisition_id   TEXT PRIMARY KEY,
            acquisition_date TEXT NOT NULL,
            description      TEXT
        );
        """
    )

    # category dimension table
    cur.execute(
        """
        CREATE TABLE intangible_categories (
            category_id   INTEGER PRIMARY KEY,
            category_name TEXT UNIQUE NOT NULL
        );
        """
    )

    # fact table
    cur.execute(
        """
        CREATE TABLE intangibles (
            id              INTEGER PRIMARY KEY,
            acquisition_id  TEXT NOT NULL,
            category_id     INTEGER NOT NULL,
            amount_million  REAL NOT NULL,
            years           INTEGER NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(acquisition_id),
            FOREIGN KEY (category_id)    REFERENCES intangible_categories(category_id)
        );
        """
    )


def _seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executemany(
        "INSERT INTO acquisitions (acquisition_id, acquisition_date, description) VALUES (?, ?, ?);",
        ACQUISITIONS,
    )
    cur.executemany(
        "INSERT INTO intangible_categories (category_id, category_name) VALUES (?, ?);",
        INTANGIBLE_CATEGORIES,
    )
    cur.executemany(
        """
        INSERT INTO intangibles (id, acquisition_id, category_id, amount_million, years)
        VALUES (?, ?, ?, ?, ?);
        """,
        INTANGIBLES,
    )
    conn.commit()

###############################################################################
# CLI / entry-point helpers
###############################################################################

def _resolve_db_path(cli_arg: str | None) -> str:
    """Determine final SQLite path considering env var & CLI flag."""
    if cli_arg:
        return cli_arg
    env = os.getenv(_DB_ALIAS_ENV)
    if env:
        return env
    return _DEFAULT_DB


def build_database(db_path: str) -> None:
    """Public helper to (re)build the SQLite DB – can be imported by tools/tests."""
    p = Path(db_path)
    if p.exists():
        p.unlink()  # start fresh each time for deterministic contents

    conn = sqlite3.connect(db_path)
    _create_schema(conn.cursor())
    _seed_data(conn)
    conn.close()
    print(f"Augmented synthetic database generated at {db_path} – OK")


def _main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic DB for amortisation task")
    parser.add_argument("--output", help="Destination path of the SQLite DB", default="synthetic_finance.db")
    args = parser.parse_args()

    path = _resolve_db_path(args.output)
    build_database(path)


if __name__ == "__main__":
    _main()