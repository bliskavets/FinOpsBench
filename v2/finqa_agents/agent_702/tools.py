import sqlite3
import os
from typing import Optional

"""
Tools for interacting with the synthetic finance database (simple version)
--------------------------------------------------------------------------
All tools hide direct SQL access from the user and expose small, well-defined
functions that can be chained together to solve the target task.

The SQLite database file is expected to be located at the path given by the
environment variable ``FINANCE_DB_PATH``; if that variable is not set, the
default name ``synthetic_finance.db`` in the current working directory is
used.

Each tool is a plain Python function with a docstring that clearly states its
purpose and the value it returns.  These functions are intended to be
imported and called by higher-level planning code or by an autonomous agent.
"""

# ---------------------------------------------------------------------------
# Helper utilities (not intended to be called directly by the agent)
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Execute a SQL query expected to return exactly one row / one value."""
    con = sqlite3.connect(_DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        con.close()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_revenue_fx_impact(year: int) -> int:
    """
    Return the unfavourable foreign-currency impact on revenues (in USD
    millions) for the specified calendar year.
    Example: get_revenue_fx_impact(2015) -> 243
    """
    value = _fetch_single_value(
        "SELECT impact_million FROM revenues_fx_impact WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"Revenue FX impact for year {year} not found in DB.")
    return int(value)


def get_net_earnings_fx_impact(year: int) -> int:
    """
    Return the unfavourable foreign-currency impact on net earnings (in USD
    millions) for the specified calendar year.
    Example: get_net_earnings_fx_impact(2015) -> 31
    """
    value = _fetch_single_value(
        "SELECT impact_million FROM net_earnings_fx_impact WHERE year = ?;",
        (year,),
    )
    if value is None:
        raise ValueError(f"Net-earnings FX impact for year {year} not found in DB.")
    return int(value)


def calculate_operating_expense_fx_impact(revenue_fx: int, net_earnings_fx: int) -> int:
    """
    Compute and return the unfavourable foreign-currency impact on operating
    expenses (in USD millions) given:
      • revenue_fx       – the impact recorded in revenues
      • net_earnings_fx  – the impact recorded in net earnings

    By definition, Operating-expense impact = Revenue impact – Net-earnings
    impact.
    Example: calculate_operating_expense_fx_impact(243, 31) -> 212
    """
    return revenue_fx - net_earnings_fx


# ---------------------------------------------------------------------------
# Convenience alias (a single-hop helper that *could* solve the task directly)
# ---------------------------------------------------------------------------

def get_operating_expense_fx_impact(year: int) -> int:
    """
    Convenience tool that wraps together the revenue and net-earnings queries
    and returns the derived operating-expense FX impact for the requested year
    in one call.  While this function can answer the question directly, an
    intelligent agent may elect to rely on the individual fine-grained tools
    above instead.
    """
    rev = get_revenue_fx_impact(year)
    net = get_net_earnings_fx_impact(year)
    return calculate_operating_expense_fx_impact(rev, net)
