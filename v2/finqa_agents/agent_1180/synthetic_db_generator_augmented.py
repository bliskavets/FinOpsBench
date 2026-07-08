import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* SQLite database than the one produced in the
baseline environment.  The main objective is to keep the information required
for answering the question *intact* while surrounding it with additional,
irrelevant-but-plausible financial data so that the reasoning path becomes
longer and the search space larger for autonomous agents.

Schema (high-level)
===================
1. commitment_details
   ------------------
   id              INTEGER PRIMARY KEY AUTOINCREMENT
   category        TEXT           -- e.g. "operating leases"
   fiscal_year     TEXT           -- "2015", "2016", …, "thereafter"
   amount_millions REAL NOT NULL  -- numeric amount already scaled to millions

2. commitment_year_totals
   ----------------------
   fiscal_year     TEXT PRIMARY KEY
   total_millions  REAL NOT NULL   -- Σ(amount_millions) for the given year

3. commitment_grand_total
   ----------------------
   id              INTEGER PRIMARY KEY CHECK (id = 1)
   grand_total_millions REAL NOT NULL   -- Σ(all yearly totals)

4. credit_ratings  (distractor – not used to solve the task)
   --------------
   agency          TEXT
   rating_long_term TEXT
   rating_short_term TEXT
   as_of_date      TEXT

5. liquidity_breakdown (distractor – not used to solve the task)
   -------------------
   source          TEXT   -- e.g. "cash_equivalents", "short_term_investments"
   amount_millions REAL
   as_of_date      TEXT

Only the first three tables are required for the correct computation, but the
latter two exist to make the DB appear more realistic/complex.
"""

def create_connection(db_path: str) -> sqlite3.Connection:
    """(Re)create a fresh SQLite DB instance."""
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Table 1: granular commitment lines
    cur.execute(
        """
        CREATE TABLE commitment_details (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category        TEXT NOT NULL,
            fiscal_year     TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Table 2: yearly roll-ups (to be populated programmatically)
    cur.execute(
        """
        CREATE TABLE commitment_year_totals (
            fiscal_year     TEXT PRIMARY KEY,
            total_millions  REAL NOT NULL
        );
        """
    )

    # Table 3: single-row grand total
    cur.execute(
        """
        CREATE TABLE commitment_grand_total (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            grand_total_millions REAL NOT NULL
        );
        """
    )

    # Distractor Tables ----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE credit_ratings (
            agency TEXT,
            rating_long_term TEXT,
            rating_short_term TEXT,
            as_of_date TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE liquidity_breakdown (
            source TEXT,
            amount_millions REAL,
            as_of_date TEXT
        );
        """
    )

    conn.commit()


def _raw_commitment_data() -> Dict[str, Dict[str, float]]:
    """Hard-coded matrix of category × year → amount (in millions)."""
    return {
        # fmt: off
        "operating leases":      {"2015": 427, "2016": 399, "2017": 366, "2018": 311, "2019": 251, "thereafter": 1050},
        "capital leases":        {"2015":  36, "2016":  35, "2017":   1, "2018":   1, "2019":   1, "thereafter":    0},
        "long-term debt":        {"2015":  46, "2016": 145, "2017":  79, "2018":  56, "2019":  37, "thereafter": 1488},
        "endorsement contracts": {"2015": 991, "2016": 787, "2017": 672, "2018": 524, "2019": 349, "thereafter": 1381},
        # Product purchase obligations mainly fall in the first year bucket.
        "product purchase obligations": {"2015": 3688, "2016": 0, "2017": 0, "2018": 0, "2019": 0, "thereafter": 0},
        "other commitments":     {"2015": 309, "2016": 108, "2017":  78, "2018":   7, "2019":   3, "thereafter":   12},
        # fmt: on
    }


def populate_commitments(conn: sqlite3.Connection) -> None:
    """Insert row-level commitment data and derive rollups."""
    cur = conn.cursor()

    # Insert granular lines ------------------------------------------------
    granular_rows: List[Tuple[str, str, float]] = []
    for category, year_dict in _raw_commitment_data().items():
        for fiscal_year, amount in year_dict.items():
            granular_rows.append((category, fiscal_year, amount))

    cur.executemany(
        """
        INSERT INTO commitment_details (category, fiscal_year, amount_millions)
        VALUES (?, ?, ?);
        """,
        granular_rows,
    )

    # Compute and insert year totals --------------------------------------
    year_totals: Dict[str, float] = {}
    for _, fiscal_year, amount in granular_rows:
        year_totals[fiscal_year] = year_totals.get(fiscal_year, 0.0) + amount

    cur.executemany(
        """
        INSERT INTO commitment_year_totals (fiscal_year, total_millions)
        VALUES (?, ?);
        """,
        list(year_totals.items()),
    )

    # Compute grand total --------------------------------------------------
    grand_total = sum(year_totals.values())
    cur.execute(
        """
        INSERT INTO commitment_grand_total (id, grand_total_millions)
        VALUES (1, ?);
        """,
        (grand_total,),
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Distractor data generation (NOT needed for the task, purely cosmetic)
# ---------------------------------------------------------------------------

def populate_distractors(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # credit_ratings dummy data
    credit_rows = [
        ("Standard & Poor's", "AA-", "A1+", "2014-05-31"),
        ("Moody's", "A1", "P1", "2014-05-31"),
    ]
    cur.executemany(
        "INSERT INTO credit_ratings VALUES (?, ?, ?, ?);",
        credit_rows,
    )

    # liquidity_breakdown dummy data
    liquidity_rows = [
        ("cash", 2500, "2014-05-31"),
        ("cash_equivalents", 1000, "2014-05-31"),
        ("short_term_investments", 1600, "2014-05-31"),
    ]
    cur.executemany(
        "INSERT INTO liquidity_breakdown VALUES (?, ?, ?);",
        liquidity_rows,
    )

    conn.commit()


# =============================================================================
# Entry-point
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination file path for the SQLite database",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_commitments(conn)
        populate_distractors(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
