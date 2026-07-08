"""tools_augmented.py – High-level helper functions an autonomous agent can invoke
against the augmented synthetic_finance.db database.

Each public function is intentionally narrow in scope so that a sensible
solution requires multiple tool calls (e.g. translating a company name to its
official ticker before fetching numeric values, then computing a growth rate
from two separate years).
"""

import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helper utilities (not exposed as tools)                            #
###############################################################################

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Run *query* expecting a single numeric scalar result."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


def _fetch_single_text(query: str, params: tuple) -> Optional[str]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else str(row[0])


def _fetch_column(query: str, params: tuple) -> List[str]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

###############################################################################
# Public tool functions                                                      #
###############################################################################


def get_company_ticker_from_name(company_name: str) -> str:
    """Return the stock-ticker symbol (e.g., "GS") for *company_name*.

    Parameters
    ----------
    company_name : str
        Full legal name, case-insensitive (e.g., "The Goldman Sachs Group, Inc.").

    Returns
    -------
    str
        The ticker symbol registered in the database.
    """
    ticker = _fetch_single_text(
        "SELECT ticker FROM companies WHERE lower(name) = lower(?) ;",
        (company_name.strip(),),
    )
    if ticker is None:
        raise ValueError(f"Unknown company name: {company_name!r}")
    return ticker


def get_financial_item_amount(ticker: str, fiscal_year: int, item_name: str) -> float:
    """Retrieve the reported amount (in millions USD) for a specific line item.

    This is a general-purpose tool capable of returning *any* income-statement
    line item, including but not limited to "total net revenues" or
    "operating expenses".

    Parameters
    ----------
    ticker : str
        Stock-ticker symbol (e.g., "GS").
    fiscal_year : int
        Four-digit year.
    item_name : str
        Exact line-item label as stored (case-insensitive match).

    Returns
    -------
    float
        The amount in millions USD.
    """
    amount = _fetch_single_value(
        """
        SELECT f.amount_millions
        FROM financials f
        JOIN fiscal_years y   ON y.year_id  = f.year_id
        JOIN companies   c   ON c.company_id = y.company_id
        JOIN line_items  i   ON i.item_id    = f.item_id
        WHERE c.ticker = ? AND y.fiscal_year = ? AND lower(i.name) = lower(?) ;
        """,
        (ticker, fiscal_year, item_name.strip()),
    )
    if amount is None:
        raise ValueError(
            f"Data not found for {ticker}-{fiscal_year}-{item_name}"
        )
    return amount


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute percentage change, rounded to one decimal place."""
    if old_value == 0:
        raise ZeroDivisionError("Base value cannot be zero when computing % change.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, 1)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools (may lead agents astray)                 #
# ---------------------------------------------------------------------------

def list_available_line_items(ticker: str) -> List[str]:
    """Return all line-item labels stored for *ticker* (across all years)."""
    return _fetch_column(
        """
        SELECT DISTINCT i.name
        FROM line_items i
        JOIN financials f   ON f.item_id = i.item_id
        JOIN fiscal_years y ON y.year_id = f.year_id
        JOIN companies c    ON c.company_id = y.company_id
        WHERE c.ticker = ?
        ORDER BY i.name COLLATE NOCASE ;
        """,
        (ticker,),
    )


def get_operating_expenses(ticker: str, fiscal_year: int) -> float:
    """Return operating expenses for a company/year (mostly irrelevant)."""
    return get_financial_item_amount(ticker, fiscal_year, "operating expenses")
