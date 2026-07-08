"""tools_augmented.py – Abstractions over the augmented synthetic_finance.db
These tools deliberately expose only *business* concepts, never raw SQL.  A
reasoning agent must chain several of them to obtain the final figure for the
question.  Some extra (non-essential) helpers are included as potential
distractions.
"""

import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed as tools)
###############################################################################

def _fetch_one(query: str, params: tuple = ()) -> Union[int, float, str, None]:
    """Run a query expected to return a single scalar value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Run a SELECT that returns multiple rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###############################################################################
# Tool definitions
###############################################################################

def get_award_type_id_by_name(type_name: str) -> int:
    """Return the primary-key ID for a given award type name.
    Example: get_award_type_id_by_name("restricted_stock")  -> 1
    """
    q = "SELECT id FROM award_types WHERE name = ?;"
    val = _fetch_one(q, (type_name,))
    if val is None:
        raise ValueError(f"Unknown award type: {type_name}")
    return int(val)


def get_status_id_by_name(status_name: str) -> int:
    """Return the primary-key ID for a status description such as
    "unvested", "vested" or "forfeited".
    """
    q = "SELECT id FROM award_status WHERE status = ?;"
    val = _fetch_one(q, (status_name,))
    if val is None:
        raise ValueError(f"Unknown status: {status_name}")
    return int(val)


def get_award_count(year: int, award_type_id: int, status_id: int) -> int:
    """Return the *count* of awards given (year_end, type, status).
    The agent must first obtain the correct `award_type_id` and `status_id` via
    the dedicated lookup tools.
    """
    q = (
        "SELECT count FROM awards_summary "
        "WHERE year_end = ? AND award_type_id = ? AND status_id = ?;"
    )
    val = _fetch_one(q, (year, award_type_id, status_id))
    if val is None:
        raise ValueError("No record found for the specified parameters.")
    return int(val)


def get_weighted_avg_fair_value(year: int, award_type_id: int, status_id: int) -> float:
    """Return the weighted-average grant-date fair value (USD) matching the key."""
    q = (
        "SELECT weighted_avg_fair_val FROM fair_values "
        "WHERE year_end = ? AND award_type_id = ? AND status_id = ?;"
    )
    val = _fetch_one(q, (year, award_type_id, status_id))
    if val is None:
        raise ValueError("No fair-value record found for the specified parameters.")
    return float(val)


def multiply_numbers(a: Union[int, float], b: Union[int, float]) -> float:
    """Multiply two numeric values.  Provided as a dedicated tool so that agents
    can off-load arithmetic rather than rely solely on in-prompt calculations.
    """
    return float(a) * float(b)

###############################################################################
# Supplementary / distractor helpers (not needed for the optimal path)
###############################################################################

def list_all_award_types() -> List[str]:
    """Return a list of all award-type names available in the database.  Mostly
    decorative; not strictly required to answer the target question.
    """
    rows = _fetch_all("SELECT name FROM award_types ORDER BY id;")
    return [r[0] for r in rows]


def list_years_for_award_type(award_type_name: str) -> List[int]:
    """Return all year_end values for which *any* records exist for a given award
    type, across all statuses.  Offered as an optional exploration tool.
    """
    type_id = get_award_type_id_by_name(award_type_name)
    rows = _fetch_all(
        "SELECT DISTINCT year_end FROM awards_summary WHERE award_type_id = ? ORDER BY year_end;",
        (type_id,),
    )
    return [int(r[0]) for r in rows]
