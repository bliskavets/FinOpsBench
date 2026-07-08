"""
Tools for querying synthetic finance data and performing calculations
====================================================================
Each tool is a plain python function with an easy-to-understand, human-readable
name.  The agent will be able to call these functions (but *not* arbitrary SQL)
when reasoning about the question.

All functions are intentionally kept small and single-purpose so that an agent
has to combine several calls (multi-hop reasoning) to arrive at the final
answer.
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

_DB_PATH = Path("synthetic_finance.db")  # default location used by db generator

###############################################################################
# Helper – internal, NOT exposed as tool (no docstring)
###############################################################################

def _get_connection():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found. Run the "
            "synthetic_db_generator.py script first."
        )
    return sqlite3.connect(str(_DB_PATH))

###############################################################################
# Exposed tools
###############################################################################

def get_cash_flow_hedge_fair_value(year: int) -> float:
    """Return the estimated fair value (in USD millions) of the company's
    cash-flow hedges for a given *year*.

    Example usage:
        >>> get_cash_flow_hedge_fair_value(2005)
        5.2
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT fair_value_million FROM cash_flow_hedges WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No fair-value information found for year {year}.")
        return float(row[0])
    finally:
        conn.close()


def list_years_with_fair_value() -> List[int]:
    """Return a sorted list of all years for which cash-flow hedge fair-value
    information is available in the database."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM cash_flow_hedges ORDER BY year")
        years = [int(r[0]) for r in cur.fetchall()]
        return years
    finally:
        conn.close()


def calculate_percentage_change(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Calculate the percentage change from *old_value* to *new_value*.

    The result is returned as a string rounded to *decimals* decimal places and
    suffixed with a percent sign.  A negative sign indicates a decrease.

    Example:
        >>> calculate_percentage_change(5.2, 4.9)
        '-5.8%'
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must not be zero for percentage change computation.")
    pct_change = (new_value - old_value) / old_value * 100.0
    rounded = round(pct_change, decimals)
    # Format with correct sign and percent symbol
    return f"{rounded}%"