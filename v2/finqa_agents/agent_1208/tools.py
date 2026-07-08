import sqlite3
from pathlib import Path
from typing import Union

"""
Domain-specific helper layer built on top of the synthetic_finance.db SQLite file.
The goal is to expose narrow, human-readable utilities that an LLM agent can
compose to answer questions about the financial disclosure without ever writing
SQL itself.

IMPORTANT:  These tools purposely hide the raw database implementation details
and encourage multi-hop reasoning.  For the target question (men’s share of
2006 total net revenues) the agent will typically:
    1. call get_net_sales("Men", 2006)            -> 255_681 (in thousands)
    2. call get_total_net_revenues(2006)           -> 430_689 (in thousands)
    3. call calculate_percentage(part, whole, 1)   -> "59.4%"

Only these three abstractions are necessary for the correct plan at this stage.
"""

# Locate the SQLite file relative to this tools.py module
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Low-level helper
###############################################################################

def _fetch_one(query: str, params: tuple) -> Union[int, float]:
    """Execute a query that is expected to return exactly one row & one column."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]
    finally:
        conn.close()

###############################################################################
# Public tools (visible to the agent)
###############################################################################

def get_net_sales(category: str, year: int) -> int:
    """Return net sales (in thousands) for the given product *category* and *year*."""
    query = """
        SELECT net_sales_thousands
        FROM product_sales
        WHERE year = ? AND LOWER(category) = LOWER(?)
    """
    return int(_fetch_one(query, (year, category)))


def get_total_net_revenues(year: int) -> int:
    """Return total net revenues (in thousands) for the specified *year*."""
    query = """
        SELECT total_net_revenues_thousands
        FROM revenue_totals
        WHERE year = ?
    """
    return int(_fetch_one(query, (year,)))


def calculate_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 1) -> str:
    """Return a string percentage representation of *part* over *whole*.

    Example:
        calculate_percentage(255681, 430689, 1)  -> "59.4%"
    """
    if whole == 0:
        raise ValueError("Denominator 'whole' must be non-zero.")
    percent = round((part / whole) * 100, decimals)
    # Format with trailing zeros according to *decimals*
    format_spec = f"{{:.{decimals}f}}%" if decimals > 0 else "{:.0f}%"
    return format_spec.format(percent)