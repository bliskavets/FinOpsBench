import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

"""Augmented toolset for interacting with the synthetic_finance.db database.
The tools intentionally expose *only* higher-level finance-domain abstractions –
never raw SQL – thereby forcing an agent to compose several tool calls to arrive
at the final answer.

Available tables (see generator for full schema):
    company(id, ticker, name)
    share_ledger(id, company_id, record_date, shares_outstanding)
    holder_statistics(id, company_id, record_date, registered_holders)
    price_history(id, company_id, trade_date, close_price)
"""

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (not exposed)                                              #
###############################################################################

def _connect():
    return sqlite3.connect(DB_PATH, isolation_level=None)


def _fetch_single_int(query: str, params: tuple) -> Optional[int]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None


def _fetch_rows(query: str, params: tuple) -> List[tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

###############################################################################
# Public tools exposed to the agent                                           #
###############################################################################

def list_all_tickers() -> List[str]:
    """Return a list of all company tickers contained in the database."""
    rows = _fetch_rows("SELECT ticker FROM company ORDER BY ticker;", ())
    return [r[0] for r in rows]


def get_company_overview(ticker: str) -> Dict[str, str]:
    """Return a small dictionary with *id* and *name* for the given *ticker*.
    Example output: {"id": 3, "name": "RegistrantCo, Inc."}
    Raises ValueError if the ticker is not found.
    """
    rows = _fetch_rows("SELECT id, name FROM company WHERE ticker = ?;", (ticker,))
    if not rows:
        raise ValueError(f"Ticker '{ticker}' not found in database")
    cid, name = rows[0]
    return {"id": cid, "name": name}


def get_company_id(ticker: str) -> int:
    """Return the internal numeric *company_id* that corresponds to *ticker*."""
    cid = _fetch_single_int("SELECT id FROM company WHERE ticker = ?;", (ticker,))
    if cid is None:
        raise ValueError(f"Unknown ticker '{ticker}'")
    return cid


def get_outstanding_shares(company_id: int, as_of_date: str) -> int:
    """Return the number of outstanding shares for *company_id* at *as_of_date*.
    If no record exists for the date, a ValueError is raised.
    """
    shares = _fetch_single_int(
        """
        SELECT shares_outstanding
          FROM share_ledger
         WHERE company_id = ? AND record_date = ?;
        """,
        (company_id, as_of_date),
    )
    if shares is None:
        raise ValueError(
            f"No outstanding-share information for company_id={company_id} on {as_of_date}"
        )
    return shares


def get_registered_holders(company_id: int, as_of_date: str) -> int:
    """Return the number of registered holders for *company_id* at *as_of_date*."""
    holders = _fetch_single_int(
        """
        SELECT registered_holders
          FROM holder_statistics
         WHERE company_id = ? AND record_date = ?;
        """,
        (company_id, as_of_date),
    )
    if holders is None:
        raise ValueError(
            f"No registered-holder information for company_id={company_id} on {as_of_date}"
        )
    return holders


def calculate_average_shares_per_holder(shares: int, holders: int) -> int:
    """Return floor division *shares // holders* (average shares per holder).
    A ZeroDivisionError is raised if *holders* is 0.
    """
    if holders == 0:
        raise ZeroDivisionError("Holders argument is zero – cannot divide")
    return shares // holders

# ---------------------------------------------------------------------------
# Distractor / additional tools (not required for the task but available)   #
# ---------------------------------------------------------------------------

def get_closing_price_on_date(ticker: str, trade_date: str) -> float:
    """Return the closing price for *ticker* on *trade_date* (if available)."""
    cid = get_company_id(ticker)
    price = _fetch_single_int(
        "SELECT close_price FROM price_history WHERE company_id = ? AND trade_date = ?;",
        (cid, trade_date),
    )
    if price is None:
        raise ValueError(f"No price data for {ticker} on {trade_date}")
    return float(price)

# What the agent sees
__all__ = [
    "list_all_tickers",
    "get_company_overview",
    "get_company_id",
    "get_outstanding_shares",
    "get_registered_holders",
    "calculate_average_shares_per_holder",
    "get_closing_price_on_date",
]