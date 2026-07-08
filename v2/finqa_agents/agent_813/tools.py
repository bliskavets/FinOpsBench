import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

# -----------------------------------------------------------------------------
# tools.py  –  Abstractions on top of the synthetic_finance.db database
# -----------------------------------------------------------------------------
# These helper functions constitute the **only interface** an agent will be
# given to retrieve data.  Direct SQL access is NOT exposed; instead, high-level
# read-only functions are provided.  Using these building blocks an agent can
# obtain the numbers needed and then perform the required reasoning steps
# (percentage calculation, comparison, etc.) in its own scratch-pad.
# -----------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")


# Internal utility (not exported as a tool)
###############################################################################

def _fetch_one(query: str, params: tuple = ()) -> Optional[float]:
    """Run a scalar SELECT and return the **first column** of the first row.

    Returns None if the query yields no rows or if the first column is NULL.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Expected SQLite database 'synthetic_finance.db' was not found. "
            "Make sure synthetic_db_generator.py has been executed before "
            "calling the tools."
        )
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# Public tools
###############################################################################

def list_business_segments() -> List[str]:
    """Return a list with the names of all business segments present.

    The list *excludes* the aggregate 'Total' helper row so that an agent can
    easily iterate over *actual* segments only.
    """
    q = """SELECT segment FROM floor_space WHERE LOWER(segment) <> 'total'"""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(q)
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_total_floor_space_for_segment(segment: str) -> float:
    """Return the *total* square feet (in millions) for a given segment.

    Example:
        >>> get_total_floor_space_for_segment("Missiles and Fire Control")
        10.6
    """
    q = """SELECT total FROM floor_space WHERE LOWER(segment) = LOWER(?)"""
    value = _fetch_one(q, (segment,))
    if value is None:
        raise ValueError(f"No data found for business segment: {segment!r}")
    return float(value)


def get_overall_company_floor_space_total() -> float:
    """Return the company-wide *total* square feet (in millions)."""
    q = """SELECT total FROM floor_space WHERE LOWER(segment) = 'total'"""
    value = _fetch_one(q)
    if value is None:
        raise RuntimeError("Aggregate total row missing from database.")
    return float(value)


# A convenience tool that may *distract* an uncareful agent.
# It returns the *sum* of OWNED+LEASED+GOV_OWNED for a segment which is the same
# as the recorded TOTAL, but forces one more reasoning step if it is used.
###############################################################################

def compute_sum_of_subcomponents(segment: str) -> Dict[str, float]:
    """Return a dictionary with owned, leased, gov_owned and their sum.

    While the table already stores the precalculated *total*, an agent might
    choose to recompute it with this helper; doing so is not strictly
    necessary but demonstrates that multiple pathways to the answer exist.
    """
    q = (
        "SELECT owned, leased, gov_owned FROM floor_space "
        "WHERE LOWER(segment) = LOWER(?)"
    )
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Expected SQLite database 'synthetic_finance.db' was not found."
        )
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(q, (segment,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for business segment: {segment!r}")
        owned, leased, gov_owned = map(float, row)
        return {
            "owned": owned,
            "leased": leased,
            "gov_owned": gov_owned,
            "sum": owned + leased + gov_owned,
        }
    finally:
        conn.close()


# What a __all__ definition does here is make it explicit which names constitute
# the *stable public interface* of this module (everything else is considered
# private implementation detail).
__all__ = [
    "list_business_segments",
    "get_total_floor_space_for_segment",
    "get_overall_company_floor_space_total",
    "compute_sum_of_subcomponents",
]