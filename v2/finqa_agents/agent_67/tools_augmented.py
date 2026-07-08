"""Augmented toolset for interacting with the synthetic_finance.db (augmented
version).  The surface is intentionally richer than the minimal toolset in
`tools.py` so that an agent has to decide what to use.

Only the functions explicitly defined below are considered *tools* from the
agent’s perspective.  Everything else is an internal helper.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Sequence

# ---------------------------------------------------------------------------
# Internal constants & helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"


def _connect(db_path: str = _DB_PATH):
    """Return a context-managed connection with row-dict factory enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _fetch_one(query: str, params: Sequence[Any] = ()) -> Any:
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


def _fetch_row(query: str, params: Sequence[Any] = ()) -> Dict[str, Any]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return dict(row) if row else {}


def _fetch_all(query: str, params: Sequence[Any] = ()) -> List[Dict[str, Any]]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
        return [dict(r) for r in rows]

# ---------------------------------------------------------------------------
# EXPOSED TOOLS – dimension discovery helpers
# ---------------------------------------------------------------------------

def list_obligation_types() -> List[str]:
    """Return all contractual-obligation names available in the DB.

    An agent might want to inspect what options are present before choosing
    which one to analyse.
    """
    rows = _fetch_all("SELECT obligation_name FROM obligations ORDER BY obligation_name;")
    return [r["obligation_name"] for r in rows]


def get_obligation_id(obligation_name: str) -> int | None:
    """Translate an obligation name to its surrogate key (id).

    Parameters
    ----------
    obligation_name : str
        The human-readable obligation name (case-insensitive).

    Returns
    -------
    int | None
        The internal id or ``None`` if not found.
    """
    return _fetch_one(
        "SELECT id FROM obligations WHERE LOWER(obligation_name)=LOWER(?)", (obligation_name,)
    )


def list_period_codes() -> List[str]:
    """Return the canonical list of period buckets used in payment schedules."""
    rows = _fetch_all("SELECT period_code FROM periods ORDER BY id;")
    return [r["period_code"] for r in rows]

# ---------------------------------------------------------------------------
# EXPOSED TOOLS – fact-table accessors
# ---------------------------------------------------------------------------

def get_payment_amount(obligation_id: int, period_code: str) -> int | None:
    """Fetch the monetary amount for a specific obligation & time bucket.

    Parameters
    ----------
    obligation_id : int
        Internal id referencing the *obligations* table.
    period_code : str
        One of the period codes returned by ``list_period_codes`` (case-insensitive).
    """
    query = (
        """
        SELECT op.amount
        FROM obligation_payments op
        JOIN periods p ON p.id = op.period_id
        WHERE op.obligation_id=? AND LOWER(p.period_code)=LOWER(?)
        """
    )
    return _fetch_one(query, (obligation_id, period_code))

# ---------------------------------------------------------------------------
# EXPOSED TOOLS – arithmetic helpers (to force tool calls for calculations)
# ---------------------------------------------------------------------------

def compute_sum(values: List[int]) -> int:
    """Return the arithmetic sum of a list of integers."""
    return sum(values)


def compute_percentage(numerator: int, denominator: int, round_to: int = 0) -> str:
    """Return ``numerator / denominator`` formatted as a percentage string.

    This is kept as a helper so the agent need not rely on the LLM’s internal
    arithmetic abilities, which may be imprecise.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero")
    pct = (numerator / denominator) * 100
    pct = round(pct, round_to)
    if round_to == 0:
        pct = int(pct)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# EXPOSED TOOLS – decoy helpers (irrelevant to the primary task)
# ---------------------------------------------------------------------------

def get_facility_locations(country: str | None = None) -> List[Dict[str, Any]]:
    """Return facilities (a red-herring table).

    Parameters
    ----------
    country : str | None
        Optional country filter.  Pure distraction; *never* needed to answer
        the operating-lease question but looks plausible in the scenario.
    """
    if country:
        return _fetch_all(
            "SELECT facility_name, country, square_feet FROM facilities WHERE LOWER(country)=LOWER(?)",
            (country,),
        )
    return _fetch_all("SELECT facility_name, country, square_feet FROM facilities;")
