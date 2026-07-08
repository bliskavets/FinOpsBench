import os
import sqlite3
from typing import List, Tuple, Dict, Optional

"""
Augmented Toolset for the synthetic finance environment.
-------------------------------------------------------
These tools are wrappers around the more elaborate schema created by
``synthetic_db_generator_augmented.py``.  They are deliberately composed so
that an agent has to chain together multiple calls to reach the final answer.

Key design choices that introduce multi-step reasoning:
1. Most read operations key off the *numeric* ``security_id`` instead of the
   more user-friendly ticker.  A dedicated helper is provided to translate a
   ticker to its id.
2. Year-end shareholder-return figures are stored in a separate table that must
   be accessed via the id.  There is no single tool that goes straight from a
   ticker symbol and year to the numeric value.
3. A handful of extra, completely irrelevant, tools are exposed.  They add
   noise to the action-space without being necessary to answer the given
   question.

All tools consult the sqlite database located at the path specified in the
``FINANCE_DB_PATH`` environment variable (default: ``synthetic_finance.db``).
"""

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

###############################################################################
# Internal helpers (not exported)                                             #
###############################################################################

def _connect():
    """Open a *read-only* connection to the Finance DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _fetch_one(query: str, params: Tuple = ()) -> Tuple:
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results: %s – %s" % (query, params))
        return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# Core tools required for the correct plan                                   #
###############################################################################


def get_security_id_by_ticker(ticker: str) -> int:
    """Return the internal numeric id for a given security *ticker* symbol.

    Example: ``get_security_id_by_ticker('DISCA')`` → 1
    """
    row = _fetch_one("SELECT id FROM securities WHERE lower(ticker) = lower(?)", (ticker,))
    return int(row[0])


def list_year_end_dates_for_security(security_id: int) -> List[str]:
    """Return all distinct year-end dates (ISO strings) for a security id sorted ASC."""
    rows = _fetch_all(
        """
        SELECT date FROM shareholder_returns
        WHERE security_id = ?
        ORDER BY date
        """,
        (security_id,),
    )
    return [r[0] for r in rows]


def get_year_end_value(security_id: int, year: int) -> float:
    """Return the shareholder-return *index_value* for the specified year-end.

    The lookup is strictly on the ISO date ``YYYY-12-31``.
    """
    date_iso = f"{year}-12-31"
    row = _fetch_one(
        """
        SELECT index_value FROM shareholder_returns
        WHERE security_id = ? AND date = ?
        """,
        (security_id, date_iso),
    )
    return float(row[0])


def compute_percent_change(start_value: float, end_value: float) -> float:
    """Return percent change from ``start_value`` to ``end_value`` (e.g. 538.56)."""
    if start_value == 0:
        raise ValueError("start_value cannot be zero.")
    return (end_value - start_value) / start_value * 100.0

###############################################################################
# Additional (noisy) tools – *not* needed for the final answer               #
###############################################################################


def list_all_tickers() -> List[str]:
    """Return every ticker symbol present in the *securities* table."""
    rows = _fetch_all("SELECT ticker FROM securities ORDER BY ticker")
    return [r[0] for r in rows]


def get_sector_of_security(ticker: str) -> str:
    """Return the industry sector of a ticker (mostly a distraction)."""
    row = _fetch_one("SELECT sector FROM securities WHERE lower(ticker)=lower(?)", (ticker,))
    return row[0]


def list_indices() -> List[str]:
    """Return names of all stock indices stored in the DB (irrelevant to answer)."""
    return [r[0] for r in _fetch_all("SELECT name FROM indices ORDER BY name")]


def list_constituents_of_index(index_name: str) -> List[str]:
    """Return ticker symbols that are constituents of the given index name."""
    rows = _fetch_all(
        """
        SELECT s.ticker
        FROM index_constituents ic
        JOIN indices i       ON i.id = ic.index_id
        JOIN securities s    ON s.id = ic.security_id
        WHERE i.name = ?
        """,
        (index_name,),
    )
    return [r[0] for r in rows]


def list_corporate_actions(ticker: str, start_year: int = 2000, end_year: int = 2100) -> List[Tuple[str, str]]:
    """Return a list of (action_date, action_type) tuples for the security in the window.

    Pure distraction for the current question.
    """
    sec_id = get_security_id_by_ticker(ticker)
    rows = _fetch_all(
        """
        SELECT action_date, action_type
        FROM corporate_actions
        WHERE security_id = ? AND action_date BETWEEN ? AND ?
        ORDER BY action_date
        """,
        (sec_id, f"{start_year}-01-01", f"{end_year}-12-31"),
    )
    return [(r[0], r[1]) for r in rows]

###############################################################################
# Public export list                                                          #
###############################################################################

__all__ = [
    # essential tools
    "get_security_id_by_ticker",
    "list_year_end_dates_for_security",
    "get_year_end_value",
    "compute_percent_change",
    # noise / auxiliary tools
    "list_all_tickers",
    "get_sector_of_security",
    "list_indices",
    "list_constituents_of_index",
    "list_corporate_actions",
]
