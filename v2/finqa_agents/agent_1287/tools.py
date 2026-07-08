"""tools.py

This file defines a handful of small, single-purpose helper functions ("tools")
that an agent can call in order to reason about the Metal Beverage Packaging –
Europe segment sales numbers contained inside the *synthetic_finance.db* SQLite
file produced by *synthetic_db_generator.py*.

Each function is intentionally narrow in scope so that a multi-hop reasoning
chain is required to obtain the final answer.  No tool gives the answer
outright; instead an agent must combine several calls:

1. Fetch the net-sales values for the relevant fiscal years.
2. Compute the year-over-year changes (which will be negative numbers because
   sales decreased).
3. Convert those signed deltas to absolute magnitudes.
4. Subtract the two magnitudes to obtain the required difference.
5. Round to one decimal place.

Only the *Metal Beverage Packaging, Europe* segment is stored in the database
at this stage, so the segment parameter is not exposed to the agent (this keeps
API friction low while still forcing the correct chain-of-thought).
"""
from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from typing import Optional

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
_SEGMENT_NAME = "Metal Beverage Packaging, Europe"


def _connect(db_path: str = _DB_PATH) -> sqlite3.Connection:
    """Return a read-only SQLite connection to *db_path*."""
    # URI mode allows opening the file read-only.  This protects the test DB
    # from accidental writes by an agent.
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# Basic data-access tool
# ---------------------------------------------------------------------------

def get_net_sales(year: int) -> float:
    """Return *net sales* (in millions of USD) for the given fiscal *year*.

    Only the Metal Beverage Packaging – Europe segment is queried.  If the year
    is not present in the database, an exception is raised.
    """
    query = (
        "SELECT net_sales FROM segment_financials "
        "WHERE segment = ? AND fiscal_year = ?;"
    )
    with closing(_connect()) as conn, closing(conn.cursor()) as cur:
        cur.execute(query, (_SEGMENT_NAME, year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net-sales figure found for year {year}.")
        (net_sales,) = row
    return float(net_sales)


# ---------------------------------------------------------------------------
# Numeric transformation helpers
# ---------------------------------------------------------------------------

def compute_sales_change(start_year: int, end_year: int) -> float:
    """Return the change in net sales from *start_year* → *end_year* (millions).

    The value is `net_sales(end_year) − net_sales(start_year)`.  A negative
    result therefore indicates a *decrease* in sales.
    """
    end_sales = get_net_sales(end_year)
    start_sales = get_net_sales(start_year)
    return end_sales - start_sales


def absolute_value(number: float) -> float:
    """Return the absolute value of *number* (i.e., `|number|`)."""
    return abs(number)


def subtract_numbers(minuend: float, subtrahend: float) -> float:
    """Return `minuend − subtrahend`.  (Plain subtraction helper)."""
    return minuend - subtrahend


def round_to_one_decimal(number: float) -> float:
    """Round *number* to a single decimal place using standard rounding rules."""
    return round(number, 1)


__all__ = [
    "get_net_sales",
    "compute_sales_change",
    "absolute_value",
    "subtract_numbers",
    "round_to_one_decimal",
]