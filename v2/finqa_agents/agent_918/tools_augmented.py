"""tools_augmented.py
A richer set of helper abstractions that sit on top of the augmented synthetic_finance.db
schema produced by synthetic_db_generator_augmented.py.

All functions are deterministic and readonly.  None of them expose raw SQL access
so that a language-model agent has to reason about which combination/sequence of
calls will yield the information required to answer the question.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _get_conn() -> sqlite3.Connection:
    """Return a *readonly* connection to the database file."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "synthetic_finance.db not found – run synthetic_db_generator_augmented.py first."
        )
    # uri mode=ro makes the connection read-only (safer for evaluation runners)
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

###############################################################################
# Public tools                                                                #
###############################################################################

def list_all_partners() -> List[str]:
    """Return the list of all partner names known to the database.

    Primarily a discovery helper – not directly needed for the final answer
    but can help the agent figure out spelling / casing.
    """
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM partners ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_partner_id(partner_name: str) -> Optional[int]:
    """Translate a partner's human name to its internal id.

    Parameters
    ----------
    partner_name : str
        Case-insensitive lookup string (e.g. "Bayer Healthcare").

    Returns
    -------
    int | None
        The partner id if found, else None.
    """
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM partners WHERE lower(name) = lower(?);",
            (partner_name.strip(),),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_partner_revenue_by_category_and_year(
    partner_id: int,
    category_name: str,
    fiscal_year: int,
) -> Optional[float]:
    """Aggregate the revenue for a given partner, category, and year.

    This requires the caller to already know the *partner_id*, which forces an
    additional tool call (two-hop reasoning).
    """
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_millions)
            FROM revenue_facts rf
            JOIN revenue_categories rc ON rf.category_id = rc.id
            WHERE rf.partner_id = ?
              AND rc.name = ?
              AND rf.fiscal_year = ?;
            """,
            (partner_id, category_name, fiscal_year),
        )
        row = cur.fetchone()
        return float(row[0]) if row and row[0] is not None else None
    finally:
        conn.close()


def get_company_total_revenue(year: int) -> Optional[float]:
    """Return the total revenue (in millions USD) for the provided fiscal year."""
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM total_revenue_by_year WHERE fiscal_year = ?;",
            (year,),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()

###############################################################################
# Distraction / auxiliary tools (not required for correct plan)               #
###############################################################################

def get_total_revenue_by_category(year: int, category_name: str) -> Optional[float]:
    """Aggregate *company-wide* revenue for the given category and year.

    Potentially useful for alternative strategies but not strictly needed for
    the target question.
    """
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_millions)
            FROM revenue_facts rf
            JOIN revenue_categories rc ON rf.category_id = rc.id
            WHERE rf.fiscal_year = ?
              AND rc.name = ?;
            """,
            (year, category_name),
        )
        row = cur.fetchone()
        return float(row[0]) if row and row[0] is not None else None
    finally:
        conn.close()


def get_quarterly_revenue(year: int, quarter: int) -> float:
    """Return *total* (all categories) revenue for a specific quarter.

    Purely a noisy helper that is irrelevant for the final answer; included to
    create more tool options that could distract a less capable model.
    """
    conn = _get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_millions)
            FROM quarterly_revenue
            WHERE fiscal_year = ? AND fiscal_quarter = ?;
            """,
            (year, quarter),
        )
        row = cur.fetchone()
        return float(row[0]) if row and row[0] is not None else 0.0
    finally:
        conn.close()