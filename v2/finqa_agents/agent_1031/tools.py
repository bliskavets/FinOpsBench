import sqlite3
from typing import List, Tuple, Dict

_DB_PATH = "synthetic_finance.db"  # All tools use the same local SQLite db

# ---------------------------------------------------------------------------
# Helper (internal – not exposed as a tool)                                    
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> float:
    """Internal helper that runs a SELECT returning a single numeric cell."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results.")
        return row[0]

# ---------------------------------------------------------------------------
# Exposed tools                                                                
# ---------------------------------------------------------------------------

def get_net_revenue(year: int) -> float:
    """Return the company net revenue (in millions of dollars) for the given year."""
    return _fetch_one(
        "SELECT net_revenue FROM net_revenue_summary WHERE year = ?;", (year,)
    )

def get_change_in_net_revenue(year: int) -> float:
    """Return the year-over-year change in net revenue between the given year and the prior year.
    For example, if year == 2004 the function returns net_revenue(2004) − net_revenue(2003).
    The value is expressed in millions of dollars (can be negative)."""
    current = get_net_revenue(year)
    prior = get_net_revenue(year - 1)
    return current - prior

def list_change_drivers(year: int) -> List[Tuple[str, float]]:
    """Return a list of (driver_name, amount_in_millions) that explain the change
    in net revenue for the specified year relative to the prior year."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(
            "SELECT driver_name, amount FROM net_revenue_drivers WHERE year = ?;",
            (year,),
        )
        return cur.fetchall()

def get_driver_amount(year: int, driver_name: str) -> float:
    """Return the numeric contribution (in millions) of a specific driver to the change
    in net revenue for the given year (relative to the previous year)."""
    return _fetch_one(
        "SELECT amount FROM net_revenue_drivers WHERE year = ? AND driver_name = ?;",
        (year, driver_name),
    )