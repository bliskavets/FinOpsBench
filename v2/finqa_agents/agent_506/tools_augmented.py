"""tools_augmented.py

Extended toolset that works with the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The database schema (relevant parts):
    benefits(id INTEGER PK, year INT, category TEXT, amount_million REAL)
    benefit_impact_flags(benefit_id INTEGER PK -> benefits.id,
                         impact_effective_rate INTEGER 0/1)
    benefit_audit_status(benefit_id INTEGER PK -> benefits.id, status TEXT)

The question we ultimately want to answer is:
    "What percent of unrecognised tax benefits would impact the effective tax
    rate if recognised in 2010?"

We expose *granular* tools so that an agent must make several hops to arrive at
that percentage instead of receiving it in a single query.
"""
from __future__ import annotations

import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper utilities (not meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a read-only connection to the sqlite database."""
    # The `check_same_thread=False` allows multiple calls from threaded agents.
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def _fetchall(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = _connect()
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()


def _fetchone(query: str, params: tuple = ()) -> Optional[sqlite3.Row]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these functions are visible to the agent
# ---------------------------------------------------------------------------

def list_benefit_ids_for_year(year: int) -> List[int]:
    """
    Return a list of *benefit IDs* that belong to the specified fiscal year.

    Example:
        >>> list_benefit_ids_for_year(2010)
        [101, 102, 103, 104, 105]
    """
    rows = _fetchall(
        "SELECT id FROM benefits WHERE year = ? ORDER BY id", (year,)
    )
    return [int(r["id"]) for r in rows]


def fetch_benefit_amount(benefit_id: int) -> float:
    """
    Given a *benefit ID*, return the dollar amount of that unrecognised tax
    benefit (in millions).

    If the ID is unknown, a ValueError is raised.
    """
    row = _fetchone(
        "SELECT amount_million FROM benefits WHERE id = ?", (benefit_id,)
    )
    if row is None:
        raise ValueError(f"Unknown benefit_id {benefit_id}")
    return float(row["amount_million"])


def would_impact_effective_rate(benefit_id: int) -> bool:
    """
    Determine whether the unrecognised tax benefit with the given ID *would*
    impact the effective tax rate if it were recognised.

    Returns:
        True  – benefit would impact ETR
        False – benefit would NOT impact ETR
    """
    row = _fetchone(
        "SELECT impact_effective_rate FROM benefit_impact_flags WHERE benefit_id = ?",
        (benefit_id,),
    )
    if row is None:
        raise ValueError(f"No impact-flag record for benefit_id {benefit_id}")
    return bool(row["impact_effective_rate"])


def get_audit_status(benefit_id: int) -> str:
    """
    Return the current audit *status* for the specified benefit ID.

    The audit status is *not* necessary to compute the desired percentage but
    may be useful for other investigative tasks.
    """
    row = _fetchone(
        "SELECT status FROM benefit_audit_status WHERE benefit_id = ?", (benefit_id,)
    )
    if row is None:
        raise ValueError(f"No audit status for benefit_id {benefit_id}")
    return str(row["status"])


# Convenience aggregators (still require two hops when combined with the above)


def total_benefit_amount_for_year(year: int) -> float:
    """
    Return the *total* amount of unrecognised tax benefits (in millions) that
    exist for the specified fiscal year, regardless of impact status.
    """
    row = _fetchone(
        "SELECT SUM(amount_million) AS total FROM benefits WHERE year = ?", (year,)
    )
    return float(row["total"]) if row and row["total"] is not None else 0.0


def total_impacting_amount_for_year(year: int) -> float:
    """
    Return the aggregate amount (in millions) of those benefits for the given
    year that *would* impact the effective tax rate if recognised.

    Note: Although this is a one-shot aggregator, an agent could also compute
    the same figure by combining `list_benefit_ids_for_year`,
    `would_impact_effective_rate` and `fetch_benefit_amount`.
    """
    row = _fetchone(
        """
        SELECT SUM(b.amount_million) AS impacting_total
        FROM benefits b
        JOIN benefit_impact_flags f ON b.id = f.benefit_id
        WHERE b.year = ? AND f.impact_effective_rate = 1
        """,
        (year,),
    )
    return float(row["impacting_total"]) if row and row["impacting_total"] is not None else 0.0

# list of exported names (helps libraries like smol-agents to introspect)
__all__ = [
    "list_benefit_ids_for_year",
    "fetch_benefit_amount",
    "would_impact_effective_rate",
    "get_audit_status",
    "total_benefit_amount_for_year",
    "total_impacting_amount_for_year",
]