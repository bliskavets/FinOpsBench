import sqlite3
from typing import List, Tuple, Dict, Any, Optional

# NOTE:
# All the tools in this file work **only** with the SQLite database produced by
# `synthetic_db_generator.py` (or its augmented sibling).  That database is, by
# default, expected to live at ``synthetic_finance.db`` in the current working
# directory.  If a different filename or path is required, set the environment
# variable ``SYNTHETIC_FIN_DB`` before importing/using these tools.
# -----------------------------------------------------------------------------
import os
DB_PATH = os.getenv("SYNTHETIC_FIN_DB", "synthetic_finance.db")

# -----------------------------------------------------------------------------
# Low-level helper (internal use only)
# -----------------------------------------------------------------------------

def _fetchone(query: str, params: Tuple[Any, ...] = ()):  # pragma: no cover
    """Run a SELECT that should return exactly one row.

    Parameters
    ----------
    query : str
        SQL query with placeholders ("?")
    params : tuple
        Positional parameters for the SQL query.

    Returns
    -------
    tuple | None
        The first row or ``None`` if no row matched.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()

# -----------------------------------------------------------------------------
# Public ­– agent-facing – tools
# -----------------------------------------------------------------------------

def list_credit_facilities() -> List[Dict[str, Any]]:
    """Return a summary list of all credit facilities currently stored.

    Each list element is a dict with keys:
        id, borrower, purpose, currency, collateralized (bool)
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            "SELECT id, borrower, purpose, currency, collateralized FROM credit_facilities"
        )
        rows = cur.fetchall()
    finally:
        conn.close()

    facilities = []
    for r in rows:
        facilities.append(
            {
                "id": r[0],
                "borrower": r[1],
                "purpose": r[2],
                "currency": r[3],
                "collateralized": bool(r[4]),
            }
        )
    return facilities


def get_facility_id_by_purpose(keyword: str) -> Optional[int]:
    """Return the *id* of the facility whose *purpose* field contains the given keyword.

    The search is case-insensitive and looks for the keyword anywhere inside the
    *purpose* text.  Returns ``None`` if no match is found.
    """
    row = _fetchone(
        "SELECT id FROM credit_facilities WHERE lower(purpose) LIKE '%' || lower(?) || '%' LIMIT 1",
        (keyword,),
    )
    return None if row is None else row[0]


def get_facility_financials(facility_id: int) -> Tuple[float, float]:
    """Given a facility ID, return ``(principal_million, interest_rate_percent)``.

    Both values are floats.  The principal is in *millions* of the original
    currency for that facility.  The rate is an annual fixed percentage.
    """
    row = _fetchone(
        "SELECT principal_million, interest_rate_percent FROM credit_facilities WHERE id = ?",
        (facility_id,),
    )
    if row is None:
        raise ValueError(f"No facility found with id={facility_id}")
    return float(row[0]), float(row[1])


def calculate_yearly_interest(principal_million: float, rate_percent: float) -> float:
    """Compute yearly interest income in the *same currency* as the principal.

    The value returned is in *millions* of that currency, rounded to one decimal
    place (0.1 precision).
    """
    interest = principal_million * rate_percent / 100.0
    # Round to one decimal so the answer matches the expected format (e.g. 2.0)
    return round(interest, 1)