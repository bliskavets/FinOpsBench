"""Augmented helpers ("tools") for the more complex synthetic_finance.db

Every function exposed here can be called by an agent.  None of them permit
arbitrary SQL – instead they encapsulate one well-defined, human-readable
operation.  Most questions will therefore require chaining several of these
helpers together.

All monetary figures are expressed in *millions* of USD, exactly as stored in
the database.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Literal, List, Dict, Any

###############################################################################
# Internal utilities (NOT exposed to the agent)                               #
###############################################################################

_DB_PATH = Path("synthetic_finance.db")

if not _DB_PATH.exists():
    raise FileNotFoundError(
        "synthetic_finance.db not found. You must run the augmented "
        "database generator first (synthetic_db_generator_augmented.py)."
    )


def _fetch_one(query: str, params: tuple) -> Any:
    """Return the very first column from the first row of *query* or *None*."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


def _fetch_all(query: str, params: tuple = ()) -> list[tuple]:
    """Return list of tuples representing the entire result set."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


###############################################################################
# Public tools                                                                #
###############################################################################

def list_all_companies() -> List[Dict[str, str]]:
    """Return a list with dictionaries holding *ticker* and *name* of every
    company present in the dataset.

    Example (structure):
        [
            {"ticker": "TCO", "name": "TargetCo, Inc."},
            {"ticker": "DCO", "name": "DistractCo Ltd."}
        ]
    """
    rows = _fetch_all("SELECT ticker, name FROM companies ORDER BY ticker", ())
    return [{"ticker": tkr, "name": nm} for tkr, nm in rows]


def get_fiscal_years_for_company(ticker: str) -> List[int]:
    """List all fiscal *years* available for the specified `ticker`."""
    rows = _fetch_all(
        """
        SELECT fy.year
          FROM fiscal_years AS fy
          JOIN companies AS c ON c.id = fy.company_id
         WHERE c.ticker = ?
         ORDER BY fy.year
        """,
        (ticker,),
    )
    return [yr for (yr,) in rows]


def get_period_end_date(ticker: str, year: int) -> str:
    """Return the ISO-formatted period-end date for `ticker` & `year`."""
    date_str = _fetch_one(
        """
        SELECT fy.period_end
          FROM fiscal_years AS fy
          JOIN companies AS c ON c.id = fy.company_id
         WHERE c.ticker = ? AND fy.year = ?
        """,
        (ticker, year),
    )
    if date_str is None:
        raise KeyError(f"No fiscal year {year} found for company '{ticker}'.")
    return str(date_str)


def get_cash_flow_amount(ticker: str, year: int, category: Literal["operating", "investing", "financing"]) -> float:  # noqa: E501
    """Return the *signed* cash-flow amount (in millions USD) for the given
    `ticker`, `year` and `category` (one of "operating", "investing",
    "financing").
    """
    amount = _fetch_one(
        """
        SELECT cfv.amount_million
          FROM cash_flow_values AS cfv
          JOIN cash_flow_categories AS cat ON cat.id = cfv.category_id
          JOIN fiscal_years        AS fy  ON fy.id  = cfv.fiscal_year_id
          JOIN companies           AS c   ON c.id   = fy.company_id
         WHERE c.ticker = ? AND fy.year = ? AND cat.code = ?
        """,
        (ticker, year, category),
    )
    if amount is None:
        raise KeyError(
            f"No cash-flow entry for ticker '{ticker}', year {year}, category '{category}'."
        )
    return float(amount)


def get_absolute_cash_flow_amount(ticker: str, year: int, category: Literal["operating", "investing", "financing"]) -> float:  # noqa: E501
    """Magnitude (absolute value) of the cash-flow amount for `ticker`/`year`/`category`."""
    return abs(get_cash_flow_amount(ticker, year, category))


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Helper that formats `numerator / denominator × 100` as a percentage string.

    Example
    -------
    >>> compute_percentage(3, 12)
    '25.0%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    pct = numerator / denominator * 100.0
    return f"{pct:.{decimals}f}%"

###############################################################################
# Additional (potentially distracting) tools                                  #
###############################################################################

def get_total_cash_flow_for_year(ticker: str, year: int) -> float:
    """Return the sum of *all three* cash-flow categories for a given company & year.
    Often *not* useful for category-specific questions but provided as context.
    """
    total = _fetch_one(
        """
        SELECT SUM(cfv.amount_million)
          FROM cash_flow_values AS cfv
          JOIN fiscal_years       AS fy  ON fy.id  = cfv.fiscal_year_id
          JOIN companies          AS c   ON c.id   = fy.company_id
         WHERE c.ticker = ? AND fy.year = ?
        """,
        (ticker, year),
    )
    if total is None:
        raise KeyError(f"No data for ticker '{ticker}' in year {year}.")
    return float(total)


def get_cash_flow_sign(ticker: str, year: int, category: str) -> str:
    """Return a textual representation ("positive" / "negative" / "zero") of the
    sign of the specified cash-flow figure.
    """
    value = get_cash_flow_amount(ticker, year, category)
    if value > 0:
        return "positive"
    if value < 0:
        return "negative"
    return "zero"