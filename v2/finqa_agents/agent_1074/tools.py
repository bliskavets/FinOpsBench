"""
Tools for interacting with the synthetic finance environment.

Every tool is a plain Python function with a clear, human-readable name and
an explanatory docstring.  The agent will be given these functions and can
call them to retrieve information or perform intermediate calculations.  The
functions purposely expose *only* the narrowly-scoped capability required to
answer the question so that an agent must compose several of them (multi-hop)
to arrive at the final result.
"""

import os
import sqlite3
from typing import Optional

_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a sqlite3 connection to the synthetic finance database."""
    return sqlite3.connect(_DB_PATH)

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_dividend_yield_percentage(year: int) -> float:
    """Return the dividend yield percentage for the given *year*.

    Example: for 2010 this returns 0.7 (meaning 0.7%).
    """
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT value
              FROM assumptions
             WHERE year = ?
               AND metric = 'dividend_yield'
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Dividend yield not found for year {year}")
        return float(row[0])

def get_year_end_stock_price(year: int) -> Optional[float]:
    """Return the company’s year-end stock price for the specified *year*.

    For 2010 the problem statement explicitly gives $22.97.  We encode that
    here as a factual constant so the agent can obtain it without having the
    scenario text.
    """
    year_to_price = {
        2010: 22.97,
        # Additional years can be added during augmentation
    }
    return year_to_price.get(year)

def compute_dividend_per_share(stock_price: float, dividend_yield_pct: float) -> float:
    """Given *stock_price* and *dividend_yield_pct* (e.g. 0.7 for 0.7%),
    compute and return the dividend per share, rounded to two decimals.
    """
    if stock_price is None:
        raise ValueError("stock_price must be provided")
    dividend = stock_price * (dividend_yield_pct / 100.0)
    # Round to 2 decimal places to match typical financial reporting
    return round(dividend, 2)
