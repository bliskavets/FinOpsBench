"""
Tools (augmented)
-----------------
High-level helper functions that sit on top of the **augmented** SQLite
schema (see `synthetic_db_generator_augmented.py`).  An agent will have
access only to the abstractions defined below – *never* to raw SQL.

The set purposefully contains more functions than are strictly necessary so
that the reasoning space is larger and a naïve agent might follow an
unproductive path.  Nevertheless there is a concise, multi-hop trajectory
that yields the correct answer.

Key tables used under the hood
    years                      – reference / distractor
    tax_benefit_balances       – stores year-start / year-end balances
    tax_benefit_transactions   – movements within a year (mostly distractor)

Crucial pieces for the target question (change between 2007 & 2008
DEC-31 balances):
    1.  get_year_end_balance(year)               → int
    2.  calculate_difference(a, b)               → int  (signed)
    3.  magnitude(value)                         → int  (absolute value)

A recommended plan is therefore:
    • b07 = get_year_end_balance(2007)
    • b08 = get_year_end_balance(2008)
    • diff = calculate_difference(b08, b07)
    • answer = magnitude(diff)
"""

import sqlite3
from typing import Dict, List

_DB_PATH = "synthetic_finance.db"

###############################################################################
# Low-level helper (internal use only)
###############################################################################

def _get_conn() -> sqlite3.Connection:
    """Return a fresh SQLite connection to the augmented DB."""
    return sqlite3.connect(_DB_PATH)

###############################################################################
# Primary tools an agent *should* compose to obtain the answer
###############################################################################

def get_year_end_balance(year: int) -> int:
    """Return the absolute balance (in millions USD) of unrecognized tax
    benefits at 31-December of *year*.
    Example
        >>> get_year_end_balance(2008)
        435
    Raises
        ValueError – if no year-end balance is available for the given year.
    """
    conn = _get_conn()
    try:
        cur = conn.execute(
            """
            SELECT amount_millions
              FROM tax_benefit_balances
             WHERE year = ?
               AND stage = 'balance_at_december_31'
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year-end balance not found for year {year}.")
        return int(row[0])
    finally:
        conn.close()


def calculate_difference(amount1: int, amount2: int) -> int:
    """Return *amount1 – amount2* (signed).  This is intentionally **not** an
    absolute difference so that an extra step may be needed.
    """
    return amount1 - amount2


def magnitude(value: int) -> int:
    """Return the absolute magnitude of *value* (i.e. `abs(value)`)."""
    return abs(value)

###############################################################################
# Auxiliary / distractor tools
###############################################################################

def list_all_years() -> List[int]:
    """Return every fiscal year stored in the reference table `years`.  While
    helpful for discovery this information is not required for the target
    computation.
    """
    conn = _get_conn()
    try:
        cur = conn.execute("SELECT year FROM years ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def get_balances_for_year(year: int) -> Dict[str, int]:
    """Return **all** balance stages for *year* as a mapping {stage: amount}.
    Mostly a convenience/distractor – an agent can extract the value for
    'balance_at_december_31' from the returned dict if desired.
    """
    conn = _get_conn()
    try:
        cur = conn.execute(
            "SELECT stage, amount_millions FROM tax_benefit_balances WHERE year = ?",
            (year,),
        )
        return {stage: int(amount) for stage, amount in cur.fetchall()}
    finally:
        conn.close()


def sum_annual_transactions(year: int) -> int:
    """Return the arithmetic sum of *signed* transaction amounts recorded for
    a given *year*.  This figure is **irrelevant** for answering the target
    question but may entice an unfocused agent.
    """
    conn = _get_conn()
    try:
        cur = conn.execute(
            "SELECT COALESCE(SUM(signed_amount), 0) FROM tax_benefit_transactions WHERE year = ?",
            (year,),
        )
        return int(cur.fetchone()[0])
    finally:
        conn.close()