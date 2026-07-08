import sqlite3
from typing import List, Tuple, Optional

# -----------------------------------------------------------------------------
# High-level helper functions (“tools”) that an agent can invoke in order to
# reason about the synthetic finance database.  The helpers hide the SQL layer
# completely – the agent is expected to interact with *only* these functions.
# -----------------------------------------------------------------------------
# IMPORTANT:  The functions are intentionally small grained so that an agent has
# to chain several of them to obtain the final answer (multi-hop reasoning).
# -----------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # Default location; the test harness builds it.


def _run_query(query: str, params: Tuple) -> List[Tuple]:
    """Internal helper – execute a read-only SQL query and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -----------------------------------------------------------------------------
# PUBLIC TOOLS
# -----------------------------------------------------------------------------

def list_capex_categories(year: int) -> List[str]:
    """
    Return the list of capital-expenditure categories that have a numeric value
    for the given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2015).
    """
    rows = _run_query(
        "SELECT category FROM capital_expenditures WHERE year = ? AND value IS NOT NULL;",
        (year,),
    )
    return [r[0] for r in rows]


def filter_categories_by_keyword(categories: List[str], keyword: str) -> List[str]:
    """
    Given a list of category names, return only those that contain *keyword*
    (case-insensitive).
    """
    keyword_low = keyword.lower()
    return [c for c in categories if keyword_low in c.lower()]


def get_capex_value(year: int, category: str) -> Optional[float]:
    """
    Fetch the numeric value (in USD millions) for *category* in *year*.
    Returns None if the row does not exist.
    """
    rows = _run_query(
        "SELECT value FROM capital_expenditures WHERE year = ? AND category = ?;",
        (year, category),
    )
    return rows[0][0] if rows else None


def calculate_percentage(part: float, whole: float, decimals: int = 2) -> float:
    """
    Return *part* as a percentage of *whole*, rounded to *decimals* decimal
    places.
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage.")
    return round(part / whole * 100, decimals)
