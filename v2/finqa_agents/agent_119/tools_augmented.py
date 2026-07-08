"""tools_augmented.py – Extended toolset that works on the augmented
synthetic_finance.db schema.

The design goal is to expose only *task-level* abstractions rather than raw
SQL, so a reasoning agent must compose several tool calls to reach the final
answer.  A few intentionally irrelevant tools are included as distractions.
"""

import sqlite3
from functools import lru_cache
from typing import Any

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – *not* meant to be used by the agent directly
# ---------------------------------------------------------------------------

def _query_scalar(sql: str, params: tuple) -> Any:
    """Run a SQL query that returns exactly one column of one row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]


def _query_optional_scalar(sql: str, params: tuple):
    """Return scalar or None when no row exists (used for noisy tools)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Core reference-lookup tools
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def get_company_id(company_name: str) -> int:
    """Return the internal company_id for a given company name."""
    sql = "SELECT company_id FROM companies WHERE name = ?"
    return int(_query_scalar(sql, (company_name,)))


@lru_cache(maxsize=None)
def get_expense_type_id(expense_name: str) -> int:
    """Return the expense_type_id for the supplied textual label."""
    sql = "SELECT expense_type_id FROM expense_types WHERE name = ?"
    return int(_query_scalar(sql, (expense_name,)))


@lru_cache(maxsize=None)
def get_functional_currency(company_id: int) -> str:
    """Return the functional (local) currency code for the given company_id."""
    sql = "SELECT functional_currency FROM companies WHERE company_id = ?"
    return str(_query_scalar(sql, (company_id,)))

# ---------------------------------------------------------------------------
# Data-retrieval tools for historical & forecast figures
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def get_historical_expense_millions_usd(company_id: int, fiscal_year: int, expense_type_id: int) -> float:
    """Return HISTORICAL amount in millions of USD."""
    sql = (
        "SELECT amount_millions_usd FROM historical_expenses "
        "WHERE company_id = ? AND fiscal_year = ? AND expense_type_id = ?"
    )
    return float(_query_scalar(sql, (company_id, fiscal_year, expense_type_id)))


@lru_cache(maxsize=None)
def get_forecast_expense_thousands_local(company_id: int, fiscal_year: int, expense_type_id: int) -> int:
    """Return FORECAST amount in *thousands of local currency units*."""
    sql = (
        "SELECT amount_thousands_local FROM forecast_expenses "
        "WHERE company_id = ? AND fiscal_year = ? AND expense_type_id = ?"
    )
    return int(_query_scalar(sql, (company_id, fiscal_year, expense_type_id)))


@lru_cache(maxsize=None)
def get_fx_rate_to_usd(currency_code: str, year: int) -> float:
    """Return the FX rate (1 currency_code → ? USD) for a given calendar year."""
    sql = "SELECT rate_to_usd FROM fx_rates WHERE currency_code = ? AND year = ?"
    return float(_query_scalar(sql, (currency_code, year)))

# ---------------------------------------------------------------------------
# Numeric helper utilities
# ---------------------------------------------------------------------------

def convert_thousands_to_millions(amount_thousands: int) -> float:
    """Convert a figure given in thousands to a *millions* floating-point value."""
    return amount_thousands / 1_000.0


def convert_local_to_usd(amount_local: float, fx_rate_to_usd: float) -> float:
    """Convert an amount in local currency to USD using the provided FX rate."""
    return amount_local * fx_rate_to_usd


def calculate_growth_rate(prev_amount: float, next_amount: float) -> float:
    """Return percentage growth from prev_amount → next_amount (negative ⇒ decline)."""
    if prev_amount == 0:
        raise ZeroDivisionError("Previous amount cannot be zero when calculating growth rate")
    return (next_amount - prev_amount) / prev_amount * 100.0

# ---------------------------------------------------------------------------
# Distraction / non-essential tools
# ---------------------------------------------------------------------------

def get_quarterly_forecast_thousands_local(company_id: int, fiscal_qtr: str, expense_type_id: int):
    """
    Fetch a quarterly forecast amount (thousands, local currency).  Provided for
    completeness; *not* required for the target question.
    """
    sql = (
        "SELECT amount_thousands_local FROM quarterly_forecasts "
        "WHERE company_id = ? AND fiscal_qtr = ? AND expense_type_id = ?"
    )
    return _query_optional_scalar(sql, (company_id, fiscal_qtr, expense_type_id))


def get_headcount(company_id: int, region: str, year: int):
    """Return headcount for a region/year – completely unrelated to amortization."""
    sql = (
        "SELECT headcount FROM headcount_by_region "
        "WHERE company_id = ? AND region = ? AND year = ?"
    )
    return _query_optional_scalar(sql, (company_id, region, year))
