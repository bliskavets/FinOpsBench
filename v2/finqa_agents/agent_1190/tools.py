import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper (internal) – we keep the connection logic in one place so every tool
# can make a fresh connection (sqlite3 connections are not inherently thread–
# safe). These helpers are not meant to be discovered / invoked by the agent
# directly, therefore they are **not** documented as tools.
# ---------------------------------------------------------------------------

def _get_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {DB_PATH.resolve()}. "
            "Make sure you have executed synthetic_db_generator.py first."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def fetch_net_revenue_for_year(year: int) -> float:
    """Return Entergy Mississippi, Inc.'s net revenue for the specified year (in millions USD).

    Arguments
    ---------
    year : int
        Fiscal year to look up (e.g. 2007 or 2008).

    Returns
    -------
    float
        Net revenue expressed in *millions* of US dollars.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM net_revenue WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net-revenue data available for fiscal year {year}.")
        return float(row[0])

# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def calculate_growth_rate(previous_value: float, current_value: float, rounding: int = 1) -> str:
    """Compute percentage growth from *previous_value* to *current_value*.

    The rate is returned as a string with a trailing percent sign, rounded
    to *rounding* decimal places using standard round-half-up conventions.

    Example
    -------
    >>> calculate_growth_rate(100, 110)
    '10.0%'
    """
    if previous_value == 0:
        raise ZeroDivisionError("Previous value must be non-zero to compute growth rate.")
    rate = (current_value - previous_value) / previous_value * 100.0
    # Round half away from zero (financial style)
    factor = 10 ** rounding
    rate = (int(rate * factor + 0.5)) / factor
    return f"{rate:.{rounding}f}%"

# ---------------------------------------------------------------------------
# TOOL 3 (auxiliary utility that makes it a multi-hop path)
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of fiscal years for which net-revenue data exists."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM net_revenue")
        years = sorted(row[0] for row in cur.fetchall())
    return years

# A registry that an external agent wrapper can read to discover available tools
__all__ = [
    "fetch_net_revenue_for_year",
    "calculate_growth_rate",
    "list_available_years",
]
