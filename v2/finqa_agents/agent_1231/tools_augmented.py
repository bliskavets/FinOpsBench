"""tools_augmented.py
---------------------------------
A richer collection of helper functions ("tools") that hide the raw SQL
layer of the augmented synthetic database and expose small, composable
APIs for an agent.  None of the functions returns the answer outright;
instead an agent must orchestrate several calls to obtain the data and
compute the final figure.

All public functions are considered part of the toolset.  Private helper
functions are prefixed with an underscore so that an agent will not call
them directly.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Union

DB_PATH = "synthetic_finance.db"  # single location of the SQLite DB

# ---------------------------------------------------------------------------
# Internal helpers (not shown to the agent)
# ---------------------------------------------------------------------------

def _run_query_one(query: str, params: Tuple) -> Union[int, float, str, None]:
    """Execute *query* and return a single scalar result (first row/col)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def _run_query_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute *query* and return a list of rows (each row = tuple)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions available to the agent
# ---------------------------------------------------------------------------

# Discovery helpers ----------------------------------------------------------

def list_equity_award_types() -> List[str]:
    """Return a list of all equity award *codes* in the database (e.g., ["RSU", "OPT", ...])."""
    rows = _run_query_all("SELECT code FROM award_types ORDER BY code", ())
    return [r[0] for r in rows]


def describe_equity_award_type(code: str) -> str:
    """Return the textual description for the specified award *code*."""
    desc = _run_query_one("SELECT description FROM award_types WHERE code = ?", (code,))
    if desc is None:
        raise ValueError(f"Unknown award type code: {code}")
    return desc

# Award-level helpers ---------------------------------------------------------

def get_award_ids_by_type(code: str) -> List[int]:
    """Return the list of *award_id* values for a given award *code*."""
    query = """
        SELECT a.id
        FROM awards AS a
        JOIN award_types AS t ON a.award_type_id = t.id
        WHERE t.code = ?
        ORDER BY a.id
    """
    rows = _run_query_all(query, (code,))
    return [r[0] for r in rows]


def get_award_overview(award_id: int) -> Dict[str, Union[str, int]]:
    """Return a small dictionary with basic metadata for *award_id* (name, date, units)."""
    query = "SELECT grant_name, grant_date, total_units FROM awards WHERE id = ?"
    row = _run_query_one(query, (award_id,))
    if row is None:
        raise ValueError(f"Award id {award_id} not found")
    # _run_query_one returns first col only, so we need full fetch:
    full_row = _run_query_all(query, (award_id,))[0]
    grant_name, grant_date, total_units = full_row
    return {
        "grant_name": grant_name,
        "grant_date": grant_date,
        "total_units": int(total_units),
    }

# Price helpers --------------------------------------------------------------

def list_price_types_for_award(award_id: int) -> List[str]:
    """Return list of price_type labels available for *award_id*."""
    query = "SELECT price_type FROM award_prices WHERE award_id = ? ORDER BY price_type"
    rows = _run_query_all(query, (award_id,))
    return [r[0] for r in rows]


def get_price_for_award(award_id: int, price_type: str) -> float:
    """Return the *price* associated with *price_type* for *award_id*."""
    query = """
        SELECT price FROM award_prices
        WHERE award_id = ? AND price_type = ?
    """
    result = _run_query_one(query, (award_id, price_type))
    if result is None:
        raise ValueError(f"Price type '{price_type}' not found for award_id {award_id}")
    return float(result)

# Computation helpers --------------------------------------------------------

def compute_total_deemed_proceeds(award_id: int, price_type: str = "grant_date_fair_value") -> float:
    """Return total_units × price for the specified *award_id* and *price_type*."""
    overview = get_award_overview(award_id)
    units = overview["total_units"]
    price = get_price_for_award(award_id, price_type)
    return units * price

# Additional, potentially distracting, helpers ------------------------------

def get_average_price_across_award_type(code: str, price_type: str = "grant_date_fair_value") -> float:
    """Return the arithmetic mean of *price_type* across *code*. Not needed for the task but might entice the agent."""
    query = """
        SELECT AVG(p.price)
        FROM award_prices AS p
        JOIN awards AS a ON p.award_id = a.id
        JOIN award_types AS t ON a.award_type_id = t.id
        WHERE t.code = ? AND p.price_type = ?
    """
    result = _run_query_one(query, (code, price_type))
    if result is None:
        raise ValueError("No matching prices found")
    return float(result)


def get_total_units_for_award_name(grant_name_substr: str) -> int:
    """Return aggregated *total_units* for grants whose name contains the substring *grant_name_substr* (case-insensitive)."""
    query = """
        SELECT SUM(total_units)
        FROM awards
        WHERE LOWER(grant_name) LIKE '%' || LOWER(?) || '%'
    """
    result = _run_query_one(query, (grant_name_substr,))
    return int(result or 0)
