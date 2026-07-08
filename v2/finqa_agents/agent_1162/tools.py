import sqlite3
from pathlib import Path
from typing import List, Union

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

######################################################################
# Low-level helpers ( kept private – not exposed as tools )
######################################################################

def _ensure_connection():
    """Return a *read-only* connection to the synthetic database.

    We always establish a new connection in *uri* mode with query parameter
    `mode=ro` so that callers cannot mutate the database even if they tried.
    """
    uri_path = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


def _fetch_single_value(query: str, params: tuple) -> Union[int, float]:
    """Utility to execute *query* with *params* and return the single cell."""
    with _ensure_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query", query, params)
        return row[0]

######################################################################
# Public Tooling API – these functions will be available to the agent
######################################################################

def get_compensation_amount(category: str, year: int) -> float:
    """Return the compensation expense (in thousands USD) for *category* & *year*.

    Example
    -------
    >>> get_compensation_amount("restricted stock", 2005)
    1677.0
    """
    query = (
        "SELECT amount_thousands FROM compensation_expense "
        "WHERE lower(category)=lower(?) AND year=?"
    )
    return _fetch_single_value(query, (category, year))


def list_available_years(category: str) -> List[int]:
    """Return a sorted list of years for which *category* data exists."""
    query = (
        "SELECT DISTINCT year FROM compensation_expense "
        "WHERE lower(category)=lower(?) ORDER BY year"
    )
    with _ensure_connection() as conn:
        cur = conn.execute(query, (category,))
        return [row[0] for row in cur.fetchall()]


def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return `part / whole * 100` formatted with *decimals* places and a % sign.

    The function is generic and can be reused for various ratio computations.
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' argument cannot be zero")
    percentage = (part / whole) * 100
    return f"{percentage:.{decimals}f}%"