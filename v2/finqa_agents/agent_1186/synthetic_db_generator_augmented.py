#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database modelling unrecognised-tax-benefit
balances for several companies, across multiple years and quarters.
Only a subset of the data is relevant for the target question but a
curious agent will have to navigate through extra rows / tables that
serve as deliberate noise.

Schema
======
1. companies
   • company_id INTEGER  PRIMARY KEY
   • name       TEXT     – canonical company legal name
   • ticker     TEXT     – stock-exchange ticker symbol

2. tax_benefit_quarterly
   • company_id INTEGER  – FK → companies(company_id)
   • year       INTEGER  – calendar year
   • quarter    INTEGER  – 1 .. 4
   • balance_million_usd REAL – quarter-end balance (in M USD)
   PRIMARY KEY (company_id, year, quarter)

The question we ultimately care about is:
    "What was the percent change in the unrecognised tax benefits from
     2008 to 2009 (for Aon)?"
Accordingly, the *true* quarter-4 balances for Aon are inserted as:
    2008-Q4 : 86.0
    2009-Q4 : 77.0
All other figures are synthetic, randomly generated and irrelevant to
answering the task (they constitute decoys).
"""
import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic payloads
# ---------------------------------------------------------------------------
COMPANIES = [
    (1, "Aon", "AON"),
    (2, "Acme Corp", "ACME"),
    (3, "Globex Corporation", "GLBX"),
]

# Helper to create random but stable numbers for the distraction rows
random.seed(42)

def _random_balance() -> float:
    """Return a random balance in the range [50; 200) with one decimal."""
    return round(random.uniform(50.0, 200.0), 1)


def _build_quarterly_rows() -> List[Tuple[int, int, int, float]]:
    """Create rows for *tax_benefit_quarterly* table.

    For companies 2 & 3 everything is random.  For company 1 (Aon) the
    specific Q4 numbers that matter to the task are hard-coded; the rest
    is random but plausible noise.
    """
    rows: List[Tuple[int, int, int, float]] = []
    for company_id, _, _ in COMPANIES:
        for year in range(2007, 2011):  # 2007, 2008, 2009, 2010
            for quarter in range(1, 5):
                if company_id == 1 and quarter == 4 and year in (2008, 2009):
                    balance = 86.0 if year == 2008 else 77.0
                else:
                    balance = _random_balance()
                rows.append((company_id, year, quarter, balance))
    return rows

# ---------------------------------------------------------------------------
# DB builder
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # Make script idempotent

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK support (off by default in SQLite)
    cur.execute("PRAGMA foreign_keys = ON;")

    # -------------------------
    # Create tables
    # -------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            name       TEXT  NOT NULL UNIQUE,
            ticker     TEXT  NOT NULL UNIQUE
        );

        CREATE TABLE tax_benefit_quarterly (
            company_id INTEGER  NOT NULL,
            year       INTEGER  NOT NULL,
            quarter    INTEGER  NOT NULL CHECK (quarter BETWEEN 1 AND 4),
            balance_million_usd REAL NOT NULL,
            PRIMARY KEY (company_id, year, quarter),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    # -------------------------
    # Populate tables
    # -------------------------
    cur.executemany(
        "INSERT INTO companies (company_id, name, ticker) VALUES (?, ?, ?);",
        COMPANIES,
    )

    quarter_rows = _build_quarterly_rows()
    cur.executemany(
        """
        INSERT INTO tax_benefit_quarterly
              (company_id, year, quarter, balance_million_usd)
        VALUES (?, ?, ?, ?);
        """,
        quarter_rows,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination .db file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))

if __name__ == "__main__":
    main()