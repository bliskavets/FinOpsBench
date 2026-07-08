"""tools.py

A thin layer of utility functions ("tools") that expose *business* facts from the
synthetic_finance.db database.  Each function carries a concise natural‐language
signature so that an LLM can decide when and how to employ it.

Only abstractions that are useful for solving the task are provided; no raw SQL
access is exposed.  The agent must combine the outputs of at least two tools to
arrive at the final answer (percentage of HELOC notional in the home-equity
portfolio for the requested reporting date).
"""

import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path(__file__).with_suffix(".db").with_name("synthetic_finance.db")

def _query_single_value(sql: str, params=()):
    """Helper: execute the SQL and return a single scalar value."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None

# ---------------------------------------------------------------------------
# Main task – related tools
# ---------------------------------------------------------------------------

def list_home_equity_snapshot_dates() -> List[str]:
    """Return a list of all reporting dates that have a home-equity snapshot.

    Dates are returned as ISO-8601 strings (YYYY-MM-DD).  This can help an
    agent discover which dates are available before retrieving numbers for a
    specific one.
    """
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT as_of_date FROM home_equity_portfolio ORDER BY as_of_date;")
        return [r[0] for r in cur.fetchall()]


def get_total_home_equity_portfolio(as_of_date: str) -> float:
    """Return the total home-equity loan portfolio (in billions) for *as_of_date*."""
    return float(
        _query_single_value(
            "SELECT total_portfolio_bil FROM home_equity_portfolio WHERE as_of_date = ?;",
            (as_of_date,),
        )
    )


def get_heloc_notional(as_of_date: str) -> float:
    """Return the notional of loans extended under home-equity lines of credit (HELOCs)
    (in billions) for *as_of_date*."""
    return float(
        _query_single_value(
            "SELECT heloc_bil FROM home_equity_portfolio WHERE as_of_date = ?;", (as_of_date,)
        )
    )

# ---------------------------------------------------------------------------
# Distractor / non-essential tools (may lure naïve agents)
# ---------------------------------------------------------------------------

def get_fixed_rate_home_equity_notional(as_of_date: str) -> float:
    """Return the notional of fixed-rate home-equity loans (in billions).  Not
    required for the final percentage but provided for completeness."""
    return float(
        _query_single_value(
            "SELECT fixed_rate_bil FROM home_equity_portfolio WHERE as_of_date = ?;",
            (as_of_date,),
        )
    )

__all__ = [
    "list_home_equity_snapshot_dates",
    "get_total_home_equity_portfolio",
    "get_heloc_notional",
    "get_fixed_rate_home_equity_notional",
]