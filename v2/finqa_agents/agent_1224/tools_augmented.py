"""tools_augmented.py

An expanded suite of helper functions that sit on top of the *augmented* SQLite
finance database created by `synthetic_db_generator_augmented.py`.

The design goal is to expose just enough information—via multiple atomic
operations—so that an agent can eventually compute the percentage increase in
Delphi Automotive PLC's cash dividend from 2015 to 2016, while also providing
additional (distracting) capabilities that are *not* required for the target
question.

Key Points
==========
1. **Two-plus hop reasoning** – The signal path requires *at least* three tool
   invocations:
      • `get_quarterly_dividends()` to fetch all four per-quarter amounts for a
        given fiscal year.
      • `compute_annual_dividend()` to aggregate the four quarterly figures
        into a yearly total (or, equivalently, select one of them and multiply
        by four).
      • `compute_percentage_increase()` to derive the final answer from the two
        yearly totals.

2. **Noise / trap tools** – Functions like `get_average_close_price()` or
   `get_stock_price_on_date()` query the *stock_prices* table, which has no
   bearing on the dividend question yet could lure a less strategic agent down
   the wrong path.

All SQL is executed internally; agents never receive raw database access.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import date
from typing import List

# ---------------------------------------------------------------------------
# Module-level configuration
# ---------------------------------------------------------------------------
_DB_PATH = os.environ.get("FINANCE_DB_PATH", "synthetic_finance.db")

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################

def _query_rows(query: str, params: tuple = ()) -> list[tuple]:
    """Run a SQL query and return *all* rows as a list of tuples."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        results = cur.fetchall()
    finally:
        conn.close()
    return results


def _query_single_value(query: str, params: tuple = ()):  # -> any
    """Execute a query expected to return exactly one scalar cell."""
    rows = _query_rows(query, params)
    if not rows or rows[0][0] is None:
        raise ValueError(f"No result for query: {query!r} {params!r}")
    return rows[0][0]

###############################################################################
# PUBLIC TOOLS                                                                #
###############################################################################

# ---- Company-centric helpers ------------------------------------------------

def list_companies() -> List[str]:
    """Return all company names present in the *companies* table."""
    rows = _query_rows("SELECT name FROM companies ORDER BY name")
    return [r[0] for r in rows]


def filter_companies_by_substring(substr: str) -> List[str]:
    """Return company names that contain the provided case-insensitive substring."""
    pattern = f"%{substr.lower()}%"
    rows = _query_rows(
        "SELECT name FROM companies WHERE LOWER(name) LIKE ? ORDER BY name", (pattern,)
    )
    return [r[0] for r in rows]


# ---- Dividend-specific helpers ---------------------------------------------

def get_quarterly_dividends(company_name: str, fiscal_year: int) -> List[float]:
    """Return a list of four quarterly dividend amounts (Q1–Q4) for the company.

    Raises if fewer than four quarters are present.
    """
    rows = _query_rows(
        """
        SELECT dividend_per_share_usd
        FROM dividends d
        JOIN companies c ON c.company_id = d.company_id
        WHERE c.name = ? AND d.fiscal_year = ?
        ORDER BY d.fiscal_quarter
        """,
        (company_name, fiscal_year),
    )
    if len(rows) != 4:
        raise ValueError(
            f"Expected 4 quarterly dividends for {company_name} in {fiscal_year}, got {len(rows)}"
        )
    return [float(r[0]) for r in rows]


def compute_annual_dividend(quarterly: List[float]) -> float:
    """Aggregate four quarterly dividend figures into a single annual number."""
    if len(quarterly) != 4:
        raise ValueError("Exactly 4 quarterly values required to compute annual dividend.")
    return round(sum(quarterly), 4)


def compute_percentage_increase(old_value: float, new_value: float) -> int:
    """Return the percentage increase from *old_value* to *new_value*, rounded."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage increase.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct)


# ---- Stock-price *noise* helpers -------------------------------------------

def get_stock_price_on_date(company_name: str, iso_date: str) -> float:
    """Return the closing price for a company on a specific ISO date (YYYY-MM-DD)."""
    price = _query_single_value(
        """
        SELECT close_price
        FROM stock_prices sp
        JOIN companies c ON c.company_id = sp.company_id
        WHERE c.name = ? AND sp.trade_date = ?
        """,
        (company_name, iso_date),
    )
    return float(price)


def get_average_close_price(company_name: str, year: int) -> float:
    """Compute the average daily closing price for a given calendar year."""
    start = date(year, 1, 1).isoformat()
    end = date(year, 12, 31).isoformat()
    avg = _query_single_value(
        """
        SELECT AVG(close_price)
        FROM stock_prices sp
        JOIN companies c ON c.company_id = sp.company_id
        WHERE c.name = ? AND sp.trade_date BETWEEN ? AND ?
        """,
        (company_name, start, end),
    )
    return round(float(avg), 4)

###############################################################################
# Re-export public symbols
###############################################################################
__all__ = [
    # Company utilities
    "list_companies",
    "filter_companies_by_substring",
    # Dividend utilities (signal path)
    "get_quarterly_dividends",
    "compute_annual_dividend",
    "compute_percentage_increase",
    # Stock-price distractions
    "get_stock_price_on_date",
    "get_average_close_price",
]
