import sqlite3
from pathlib import Path
from typing import List, Dict, Any

"""
Augmented tool-layer that provides **higher-level abstractions** on top of the
`synthetic_finance.db` created by `synthetic_db_generator_augmented.py`.
All SQL stays internal so that an agent only interacts with well-described
Python callables.

The design purpose is to expose only *partial* pieces of information, so that
an agent has to combine several tool calls (multiple hops) to reach the final
answer.
"""

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers (not exposed through __all__)
# ---------------------------------------------------------------------------

def _get_conn():
    """Return a new sqlite3 connection to the synthetic finance DB."""
    return sqlite3.connect(_DB_PATH)


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()):  # -> tuple | None
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_calendar_years() -> List[int]:
    """Return a sorted list of distinct calendar years for which valuation data exists."""
    rows = _fetchall(
        "SELECT DISTINCT calendar_year FROM valuation_periods ORDER BY calendar_year;"
    )
    return [r[0] for r in rows]


def get_period_ids_for_year(year: int) -> List[int]:
    """Return all period_ids (primary-key values) that belong to *calendar* `year`."""
    rows = _fetchall(
        "SELECT id FROM valuation_periods WHERE calendar_year = ? ORDER BY id;",
        (year,),
    )
    return [r[0] for r in rows]


def get_period_label(period_id: int) -> str:
    """Return the full textual label (e.g. "balance at may 31 2014") for `period_id`."""
    row = _fetchone(
        "SELECT period_label FROM valuation_periods WHERE id = ?;",
        (period_id,),
    )
    if row is None:
        raise ValueError(f"Unknown period_id {period_id}")
    return row[0]


def search_periods_by_keyword(keyword: str) -> List[int]:
    """Return all period_ids whose label contains the given *case-insensitive* keyword."""
    pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        "SELECT id FROM valuation_periods WHERE lower(period_label) LIKE ? ORDER BY id;",
        (pattern,),
    )
    return [r[0] for r in rows]


def has_reported_balance(period_id: int) -> bool:
    """Return True iff a *reported* (is_adjusted = 0) balance exists for `period_id`."""
    row = _fetchone(
        "SELECT 1 FROM valuation_balances WHERE period_id = ? AND is_adjusted = 0 LIMIT 1;",
        (period_id,),
    )
    return row is not None


def get_reported_balance(period_id: int) -> int:
    """Return the *reported* valuation-allowance balance (in thousands) for `period_id`.

    Raises
    ------
    ValueError
        If no reported row exists for the given period.
    """
    row = _fetchone(
        "SELECT amount FROM valuation_balances WHERE period_id = ? AND is_adjusted = 0;",
        (period_id,),
    )
    if row is None:
        raise ValueError(
            f"No reported balance found for period_id {period_id}. "
            "(Maybe only adjusted balances exist.)"
        )
    return row[0]


def get_adjusted_balances(period_id: int) -> List[int]:
    """Return *all* adjusted balances (is_adjusted = 1) that exist for the period.
    Primarily a distractor tool; not needed for solving the main task."""
    rows = _fetchall(
        "SELECT amount FROM valuation_balances WHERE period_id = ? AND is_adjusted = 1;",
        (period_id,),
    )
    return [r[0] for r in rows]


def list_tax_allowance_components(period_id: int) -> List[Dict[str, Any]]:
    """Return the breakdown of tax-allowance components for a given period.
    Distractor tool to add noise to the agent's observation space."""
    rows = _fetchall(
        "SELECT component_name, component_amt FROM tax_allowance_components "
        "WHERE period_id = ? ORDER BY component_name;",
        (period_id,),
    )
    return [{"component_name": r[0], "component_amt": r[1]} for r in rows]


__all__ = [
    "list_calendar_years",
    "get_period_ids_for_year",
    "get_period_label",
    "search_periods_by_keyword",
    "has_reported_balance",
    "get_reported_balance",
    "get_adjusted_balances",
    "list_tax_allowance_components",
]