"""tools_augmented.py

An expanded toolbox for the *augmented* synthetic finance database.  The new
schema is richer and therefore this module provides more capabilities than the
minimal `tools.py` counterpart.  A solving agent now has to:

    1. Resolve a human-supplied identifier (ticker, full name or alias) to the
       internal *company_id*.
    2. Collect the cumulative return figures for the first and last years of
       the five-year window.
    3. Convert those two numbers into the requested percentage figure.

Several additional tools are exposed that are **not** required for the correct
solution but exist to enlarge the search space and potentially distract the
agent.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH = "synthetic_finance.db"  # default location created by the generator

# ---------------------------------------------------------------------------
# Internal helpers (not exported)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Core tools – sufficient to derive the correct answer
# ---------------------------------------------------------------------------

def resolve_company_identifier(identifier: str) -> Optional[int]:
    """Translate *identifier* (ticker, official name or alias) to *company_id*.

    Search order: exact ticker (case-insensitive) → exact company name → alias.

    Parameters
    ----------
    identifier : str
        Any of the above accepted forms.

    Returns
    -------
    Optional[int]
        The internal identifier or *None* when nothing matches.
    """

    ident = identifier.strip().lower()
    with _get_conn() as conn:
        cur = conn.cursor()

        # 1. Ticker symbol
        cur.execute("SELECT id FROM companies WHERE lower(ticker) = ? LIMIT 1;", (ident,))
        row = cur.fetchone()
        if row:
            return row[0]

        # 2. Official company name
        cur.execute("SELECT id FROM companies WHERE lower(name) = ? LIMIT 1;", (ident,))
        row = cur.fetchone()
        if row:
            return row[0]

        # 3. Alias table
        cur.execute(
            """
            SELECT company_id
            FROM company_aliases
            WHERE lower(alias) = ?
            LIMIT 1;
            """,
            (ident,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_year_end_cumulative_return(company_id: int, year: int) -> Optional[float]:
    """Return the *cumulative return* for *company_id* at 31-Dec-<year>."""
    date = f"{year}-12-31"
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM cumulative_returns
            WHERE company_id = ? AND as_of_date = ?
            LIMIT 1;
            """,
            (company_id, date),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


def calculate_percentage_return(start_value: float, end_value: float) -> str:
    """Convert *start_value* and *end_value* to a rounded percentage string."""
    if start_value == 0:
        raise ValueError("start_value cannot be zero")
    pct = round((end_value / start_value) * 100)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not needed for the right plan)
# ---------------------------------------------------------------------------

def search_companies(keyword: str) -> List[Tuple[int, str, str]]:
    """Return a list of (company_id, ticker, name) where *keyword* appears."""
    kw = f"%{keyword.lower()}%"
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, ticker, name
            FROM companies
            WHERE lower(ticker) LIKE ? OR lower(name) LIKE ?
            ORDER BY name;
            """,
            (kw, kw),
        )
        return cur.fetchall()


def list_year_end_cumulative_returns(company_id: int, start_year: int, end_year: int) -> List[Tuple[int, float]]:
    """Return (year, value) tuples for *company_id* from *start_year* to *end_year*."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT substr(as_of_date, 1, 4) AS yr, value
            FROM cumulative_returns
            WHERE company_id = ? AND yr BETWEEN ? AND ?
            ORDER BY yr;
            """,
            (company_id, str(start_year), str(end_year)),
        )
        return [(int(yr), float(val)) for yr, val in cur.fetchall()]


def get_industry_companies(industry_name: str) -> List[str]:
    """Return official names of companies that belong to *industry_name*."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.name
            FROM companies c
            JOIN industries i ON i.id = c.industry_id
            WHERE lower(i.name) = lower(?)
            ORDER BY c.name;
            """,
            (industry_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_daily_close(company_id: int, trade_date: str) -> Optional[float]:
    """Return the daily closing price (irrelevant for the main task)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT close_price FROM daily_prices WHERE company_id = ? AND trade_date = ? LIMIT 1;",
            (company_id, trade_date),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


# ---------------------------------------------------------------------------
# Public symbol export so the agent can auto-register the tools
# ---------------------------------------------------------------------------
__all__ = [
    # Core path
    "resolve_company_identifier",
    "get_year_end_cumulative_return",
    "calculate_percentage_return",
    # Extras / distractors
    "search_companies",
    "list_year_end_cumulative_returns",
    "get_industry_companies",
    "get_daily_close",
]