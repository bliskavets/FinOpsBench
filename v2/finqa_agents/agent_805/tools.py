import sqlite3
from typing import List, Union

# ---------------------------------------------------------------------------
# All tool functions below are **atomic** helpers meant to be called by an
# autonomous agent.  None of them exposes a raw SQL interface – they encapsulate
# the underlying database so that the agent must chain several tools together
# to reach the final answer.
# ---------------------------------------------------------------------------

DB_FILE = "synthetic_finance.db"  # Default location used by the generator


def _fetch_one(query: str, params: Union[tuple, list] = ()):  # internal helper
    """Run a SELECT that is expected to return a single row / single column."""
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("No data found for the given parameters")
    return row[0]

# ---------------------------------------------------------------------------
# Public tools to be used by the agent
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a list with all fiscal years for which Space Systems financial
    figures exist in the database.  The list is **not guaranteed to be sorted**
    so an agent might want to sort it before further processing."""
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM space_systems_financials")
        years = [row[0] for row in cur.fetchall()]
    return years


def get_net_sales_millions(year: int) -> int:
    """Given a fiscal year (e.g., 2013) return Space Systems net sales for that
    year in *millions* of USD."""
    value = _fetch_one(
        "SELECT net_sales_millions FROM space_systems_financials WHERE year = ?",
        (year,),
    )
    return int(value)


def compute_average(numbers: List[Union[int, float]]) -> float:
    """Compute the arithmetic mean of the provided list of numeric values and
    return the result as a float (no rounding performed)."""
    if not numbers:
        raise ValueError("Cannot compute average of an empty list")
    return sum(numbers) / len(numbers)


def round_to_int(value: float) -> int:
    """Round the given float to the nearest integer using standard rounding
    rules and return it as an int."""
    return int(round(value))

# A convenience list that smolagents can introspect to discover tools
__all__ = [
    "list_available_years",
    "get_net_sales_millions",
    "compute_average",
    "round_to_int",
]
