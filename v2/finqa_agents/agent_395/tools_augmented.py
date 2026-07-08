"""tools_augmented.py – Augmented toolset wrapped around the synthetic_finance.db

These tools purposely expose the augmented DB through a *normalised* public
API that requires multiple hops to reach the answer.  Agents are **not** given
SQL-level access; they must compose the provided abstractions to gather the
needed numbers.
"""

from pathlib import Path
import sqlite3
from typing import List, Tuple

###############################################################################
# Internal helpers (NOT exposed to the agent)
###############################################################################

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _open_conn():
    return sqlite3.connect(_DB_PATH.as_posix())


def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Run query, return first row, raise if none."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for given parameters")
    return row

###############################################################################
# PUBLIC TOOLS – available for the agent
###############################################################################


def resolve_year_to_id(year: int) -> int:
    """Return the internal database identifier for the given fiscal *year*.

    Example
    -------
    >>> resolve_year_to_id(2014)
    2  # (value may vary depending on DB build)
    """
    (row_id,) = _fetch_one(
        "SELECT id FROM years WHERE year = ?;",
        (year,),
    )
    return int(row_id)


def list_available_years() -> List[int]:
    """List all fiscal years that exist in the database (for discovery)."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT year FROM years ORDER BY year;")
    years = [int(r[0]) for r in cur.fetchall()]
    conn.close()
    return years


def list_revenue_types() -> List[str]:
    """Return all revenue type names stored in the DB (for discovery)."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM revenue_types ORDER BY name;")
    names = [r[0] for r in cur.fetchall()]
    conn.close()
    return names


def fetch_revenue_amount(year_id: int, revenue_type_name: str) -> float:
    """Fetch the *amount* for a given (year_id, revenue_type_name) combination.

    Parameters
    ----------
    year_id : int
        The surrogate key returned by `resolve_year_to_id`.
    revenue_type_name : str
        Exact name as stored in the revenue_types table (e.g. "total_sales").
    """
    query = (
        "SELECT r.amount\n"
        "FROM revenues r\n"
        "JOIN revenue_types t ON r.revenue_type_id = t.id\n"
        "WHERE r.year_id = ? AND t.name = ?;"
    )
    (amount,) = _fetch_one(query, (year_id, revenue_type_name))
    return float(amount)


# ---------------------------------------------------------------------------
# Convenience helper (one-liner) to avoid arithmetic mistakes.
# ---------------------------------------------------------------------------

def calculate_percentage(numerator: float, denominator: float, decimals: int = 2) -> str:
    """Return `numerator / denominator` as a percentage string with *decimals*.

    Example
    -------
    >>> calculate_percentage(2, 8)
    '25.00%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    pct_raw = (numerator / denominator) * 100
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(pct_raw)


# ---------------------------------------------------------------------------
# Distraction / trap tools (not needed for the correct answer)
# ---------------------------------------------------------------------------

def fetch_segment_revenue(segment_name: str, year: int) -> float:
    """Return revenue for *segment_name* in *year* (irrelevant to the question).

    Provided to add realism and potential distraction for an agent.
    """
    year_id = resolve_year_to_id(year)
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM segments WHERE segment_name = ?;", (segment_name,))
    row = cur.fetchone()
    if row is None:
        conn.close()
        raise ValueError("Unknown segment name")
    segment_id = row[0]
    cur.execute(
        "SELECT revenue FROM segment_revenues WHERE segment_id = ? AND year_id = ?;",
        (segment_id, year_id),
    )
    rev_row = cur.fetchone()
    conn.close()
    if rev_row is None:
        raise ValueError("No segment revenue for the given year")
    return float(rev_row[0])


__all__ = [
    "resolve_year_to_id",
    "list_available_years",
    "list_revenue_types",
    "fetch_revenue_amount",
    "calculate_percentage",
    "fetch_segment_revenue",  # intentionally irrelevant
]