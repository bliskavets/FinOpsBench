import os
import sqlite3
from typing import List, Dict, Union

# Default path to the SQLite database.  This can be overridden at runtime by
# setting the environment variable `SYNTHETIC_FINANCE_DB` so that evaluation
# harnesses can point to a temporary location if required.
DB_PATH: str = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper – internal only (not intended to be called by an agent directly)
# ---------------------------------------------------------------------------

def _query_single_value(query: str, params: tuple) -> Union[int, float]:
    """Internal helper that executes a query expected to return a single
    scalar value (e.g., the revenue for a particular year).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in the database.")
    return row[0]

# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def list_years_with_revenue() -> List[int]:
    """Return a list of years for which equity-method revenue information is
    available.  Useful for discovering which periods can be analysed.
    """
    query = "SELECT year FROM equity_method_revenues ORDER BY year;"
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query)
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_revenue_for_year(year: int) -> int:
    """Return the revenue (in USD millions) for equity-method investments for
    a given calendar year.

    Example:
        >>> get_revenue_for_year(2001)
        6147
    """
    query = "SELECT revenue_million_usd FROM equity_method_revenues WHERE year = ?;"
    return int(_query_single_value(query, (year,)))


def calculate_percentage_change(original_value: Union[int, float], new_value: Union[int, float]) -> int:
    """Compute the percentage change from *original_value* to *new_value* and
    return the result rounded to the nearest whole percentage point.

    A negative result indicates a decline, a positive result indicates an
    increase.
    """
    if original_value == 0:
        raise ValueError("Cannot compute percentage change from a zero baseline.")
    change = (new_value - original_value) / original_value * 100
    return round(change)


def format_as_percentage(value: Union[int, float]) -> str:
    """Format a numeric value as a percentage string suitable for reporting.
    Example:  -54  ->  "-54%"
    """
    return f"{round(value)}%"