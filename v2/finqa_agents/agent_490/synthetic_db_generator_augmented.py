"""synthetic_db_generator_augmented.py

Builds an *augmented* SQLite database that models a richer subset of the
financial-assurance disclosures.  The schema now decomposes the previously
single aggregate number for outstanding surety bonds into separate rows for
(i) the investee company and (ii) its parent.  Additional, distractor tables
are inserted so that an agent must choose the correct path (via the tools) to
arrive at the right answer.

Schema (v2)
===========
1. companies
   ─────────
   company_id   INTEGER  PRIMARY KEY
   name         TEXT     – descriptive name of the entity
   role         TEXT     – e.g. "investee", "parent", "third_party"

2. surety_bonds
   ─────────────
   company_id         INTEGER   – FK → companies.company_id
   year               INTEGER   – calendar year
   outstanding_amt    REAL      – USD millions
   PRIMARY KEY (company_id, year)

3. letters_of_credit   (irrelevant for the target question but mentioned in
   ─────────────────     the 10-K snippet)
   year               INTEGER PRIMARY KEY
   loc_amount         REAL   – USD millions

4. lease_obligations  (decoy table; entirely unrelated to the ratio task)
   ─────────────────
   lease_id          INTEGER PRIMARY KEY
   year              INTEGER
   undiscounted_amt  REAL

Only tables (1) and (2) are required to compute the correct answer, but the
others are present to increase the problem’s complexity.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Data preparation helpers
# ---------------------------------------------------------------------------

COMPANY_ROWS: List[Tuple[int, str, str]] = [
    (1, "GreenField Surety Co.", "investee"),
    (2, "GreenField Holdings (Parent)", "parent"),
    (3, "Acme Risk Partners", "third_party"),  # distractor entity
]

# Each tuple: (company_id, year, amount_in_millions)
SURETY_BOND_ROWS: List[Tuple[int, int, float]] = [
    # 2008 – historical, irrelevant year (decoy)
    (1, 2008, 350.0),  # investee
    (2, 2008, 330.0),  # parent

    # 2009 – **crucial**
    (1, 2009, 380.1),
    (2, 2009, 395.1),  # 380.1 + 395.1 = 775.2

    # 2010 – **crucial**
    (1, 2010, 430.0),
    (2, 2010, 425.0),  # 430.0 + 425.0 = 855.0

    # 2011 – forward-looking, another decoy
    (1, 2011, 440.0),
    (2, 2011, 435.0),

    # Third-party data to clutter the table
    (3, 2009, 100.0),
    (3, 2010, 120.0),
]

LETTERS_OF_CREDIT_ROWS: List[Tuple[int, float]] = [
    (2008, 70.0),
    (2009, 67.4),
    (2010, 45.0),
    (2011, 40.0),
]

LEASE_ROWS: List[Tuple[int, int, float]] = [
    (1, 2009, 25.0),
    (2, 2010, 27.5),
    (3, 2011, 30.2),
]

# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_database(path: str) -> None:
    """Create (or replace) an SQLite database at *path* with the augmented schema
    and populate it with synthetic data.
    """

    # Start from a clean slate so that reruns are reproducible.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. companies
    cur.execute(
        """
        CREATE TABLE companies (
            company_id  INTEGER PRIMARY KEY,
            name        TEXT    NOT NULL,
            role        TEXT    NOT NULL
        );
        """
    )

    # 2. surety_bonds
    cur.execute(
        """
        CREATE TABLE surety_bonds (
            company_id        INTEGER NOT NULL,
            year              INTEGER NOT NULL,
            outstanding_amt   REAL    NOT NULL,
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    # 3. letters_of_credit (decoy – but plausible in context)
    cur.execute(
        """
        CREATE TABLE letters_of_credit (
            year        INTEGER PRIMARY KEY,
            loc_amount  REAL    NOT NULL
        );
        """
    )

    # 4. lease_obligations (additional decoy)
    cur.execute(
        """
        CREATE TABLE lease_obligations (
            lease_id           INTEGER PRIMARY KEY,
            year               INTEGER NOT NULL,
            undiscounted_amt   REAL    NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert data
    # ------------------------------------------------------------------

    cur.executemany(
        "INSERT INTO companies (company_id, name, role) VALUES (?, ?, ?);",
        COMPANY_ROWS,
    )

    cur.executemany(
        "INSERT INTO surety_bonds (company_id, year, outstanding_amt) VALUES (?, ?, ?);",
        SURETY_BOND_ROWS,
    )

    cur.executemany(
        "INSERT INTO letters_of_credit (year, loc_amount) VALUES (?, ?);",
        LETTERS_OF_CREDIT_ROWS,
    )

    cur.executemany(
        "INSERT INTO lease_obligations (lease_id, year, undiscounted_amt) VALUES (?, ?, ?);",
        LEASE_ROWS,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the augmented finance SQLite database for the surety-bond environment.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
