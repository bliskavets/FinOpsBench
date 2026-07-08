"""tools_augmented.py
Extended toolset operating on the augmented synthetic_finance.db database.
All database access is encapsulated so that an agent interacts only through
well-defined, documented helpers.  None of the helpers expose raw SQL.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal shared helpers (not exported as tools)
# ---------------------------------------------------------------------------

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _open_conn():  # pragma: no cover
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Tool 1 – obtain the internal identifier for a company
# ---------------------------------------------------------------------------

def lookup_company_id(company_name: str) -> Optional[int]:
    """Return the *id* of *company_name* from the *companies* table.

    Parameters
    ----------
    company_name : str
        Human-readable company name (case-insensitive).

    Returns
    -------
    int | None
        The primary-key of the company if found, otherwise ``None``.
    """
    conn = _open_conn()
    try:
        cur = conn.execute(
            "SELECT id FROM companies WHERE lower(name) = lower(?)", (company_name,)
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 2 – fetch cumulative return *once the company_id is known*
# ---------------------------------------------------------------------------

def get_cumulative_return(company_id: int, year: int) -> Optional[float]:
    """Return the *cumulative total return* for *company_id* and *year*.

    Parameters
    ----------
    company_id : int
        Primary-key of the company (see :func:`lookup_company_id`).
    year : int
        Fiscal year of interest (e.g. ``2013``).

    Returns
    -------
    float | None
        The cumulative total return or ``None`` if the record does not exist.
    """
    conn = _open_conn()
    try:
        cur = conn.execute(
            """
            SELECT return
            FROM cumulative_returns
            WHERE company_id = ? AND year = ?
            """,
            (company_id, year),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 3 – retrieve the baseline investment amount
# ---------------------------------------------------------------------------

def get_baseline_investment() -> float:
    """Return the *baseline* amount used for every cumulative-return line.

    The information is stored in its own table (``baselines``) so that an
    agent needs a dedicated call rather than hard-coding the value.
    """
    conn = _open_conn()
    try:
        cur = conn.execute("SELECT amount FROM baselines WHERE id = 1")
        (amount,) = cur.fetchone()
        return float(amount)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 4 – generic percentage calculator
# ---------------------------------------------------------------------------

def calc_percentage_change(start_value: float, end_value: float) -> float:
    """Compute *end_value – start_value* and return the result.

    Because the baseline is 100, the delta directly represents the percentage
    gain/loss over the period.
    """
    return end_value - start_value


# ---------------------------------------------------------------------------
# Tool 5 – distractor: list sectors (NOT needed to answer the question)
# ---------------------------------------------------------------------------

def list_all_sectors() -> List[str]:
    """Return the distinct list of sectors present in *companies* table.

    The function is a plausible helper yet completely irrelevant to the
    cumulative-return question – included deliberately as noise.
    """
    conn = _open_conn()
    try:
        cur = conn.execute("SELECT DISTINCT sector FROM companies WHERE sector IS NOT NULL")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 6 – distractor: fetch company special events (NOT required)
# ---------------------------------------------------------------------------

def get_company_special_events(company_name: str) -> List[dict]:
    """Return a list of special corporate events for *company_name*.

    The result is *never* needed for this particular question – it is provided
    solely to increase the tool surface and force the agent to choose wisely.
    """
    conn = _open_conn()
    try:
        company_id = lookup_company_id(company_name)
        if company_id is None:
            return []
        cur = conn.execute(
            "SELECT event_date, description FROM special_events WHERE company_id = ?",
            (company_id,),
        )
        return [{"date": row[0], "description": row[1]} for row in cur.fetchall()]
    finally:
        conn.close()
