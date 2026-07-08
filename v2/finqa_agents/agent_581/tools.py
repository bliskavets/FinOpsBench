import sqlite3
from typing import Optional

"""
High-level helper utilities ("tools") for financial analysis.
These are the only callable interfaces that an agent will be able to use.
Each tool hides the underlying SQL queries and returns small, well defined
pieces of information.  The question that must ultimately be answered is:

    "What is the net income margin for 2015?"

To make the reasoning multistep, the tools are deliberately granular:

1. get_net_sales(year)      – fetch the net sales for the requested year.
2. get_net_earnings(year)   – fetch the net earnings for the requested year.
3. calculate_ratio(n, d)    – compute a generic ratio given a numerator and
                               a denominator.
4. format_percentage(x)     – turn the raw ratio (e.g. 0.078) into the final
                               percentage string with one decimal place and
                               a percent sign (e.g. "7.8%").

By chaining these four tools an agent (or the reference `correct_plan.py`)
can obtain the final answer, but no single tool alone is enough.
"""

# Path to the SQLite database that `synthetic_db_generator.py` creates.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Utility – internal helper to run a single-value query (NOT exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Execute a query that is expected to return a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else float(row[0])
    finally:
        conn.close()


# --------------------
# Public tool: sales
# --------------------

def get_net_sales(year: int) -> float:
    """Return net sales for the specified fiscal year (in millions of USD)."""
    value = _fetch_single_value(
        "SELECT net_sales FROM financials WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"Net sales for year {year} not found in database.")
    return value


# -----------------------
# Public tool: earnings
# -----------------------

def get_net_earnings(year: int) -> float:
    """Return net earnings for the specified fiscal year (in millions of USD)."""
    value = _fetch_single_value(
        "SELECT net_earnings FROM financials WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"Net earnings for year {year} not found in database.")
    return value


# --------------------------
# Public tool: generic ratio
# --------------------------

def calculate_ratio(numerator: float, denominator: float) -> float:
    """Compute a simple ratio. Caller is responsible for both operands."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator for ratio calculation is zero.")
    return numerator / denominator


# -----------------------------------
# Public tool: pretty percentage text
# -----------------------------------

def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a float (e.g., 0.078) as a human-readable percentage string."""
    pct_value = round(value * 100, decimals)
    # Ensure the number of decimals is fixed (e.g., 7.0 → "7.0%", not "7%")
    fmt = f"{pct_value:.{decimals}f}%"
    return fmt


__all__ = [
    "get_net_sales",
    "get_net_earnings",
    "calculate_ratio",
    "format_percentage",
]