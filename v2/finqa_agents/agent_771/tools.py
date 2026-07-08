import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default location that the generator writes to


def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper that executes a read-only query against the SQLite database
    used for this environment and returns all rows.
    This helper is **not** exposed to the agent. It exists solely so that the
    public tool functions below can stay small and focused on a single task.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public Tools (these are the only functions the agent will be able to call)
# ---------------------------------------------------------------------------

def get_expected_volatility(year: int) -> Optional[float]:
    """Look up the expected stock-option volatility (in percent, e.g. 28.7) that
    the company used for the given fiscal year. If the year does not exist in
    the database, the function returns None.
    Example usage:
        >>> get_expected_volatility(2009)
        28.7
    """
    rows = _run_query(
        "SELECT volatility FROM expected_volatility WHERE year = ?", (year,)
    )
    return rows[0][0] if rows else None


def list_years_with_available_volatility() -> List[int]:
    """Return a sorted list of fiscal years for which an expected volatility
    assumption is available in the disclosure.
    Example:
        >>> list_years_with_available_volatility()
        [2008, 2009, 2010]
    """
    rows = _run_query("SELECT year FROM expected_volatility ORDER BY year")
    return [r[0] for r in rows]


def compute_percentage_change(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Given two numeric values, compute the percentage change from *old_value*
    to *new_value* and format it as a percentage string rounded to *decimals*
    decimal places.
    Formula:
        (new_value − old_value) / old_value × 100

    Example:
        >>> compute_percentage_change(27.3, 28.7)
        '5.2%'
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percentage change")
    change = (new_value - old_value) / old_value * 100
    return f"{round(change, decimals)}%"