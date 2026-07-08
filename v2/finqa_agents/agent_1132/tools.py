#!/usr/bin/env python3
"""
Tools for interacting with the synthetic finance SQLite database.

Every tool is a small helper function that performs **one** specific job so that
an agent has to combine several of them to reach the final answer.  All SQL
queries are hidden behind these abstractions – the agent never sees raw SQL or
schema details.

All tools assume the database is stored in the file ``synthetic_finance.db`` in
the current working directory.  They open a short-lived read-only connection for
each invocation so that calls are side-effect–free and parallelisable.
"""
from __future__ import annotations

import sqlite3
from typing import Literal

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (not exposed as a tool)
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple) -> float:
    """Run a SQL query that is expected to return exactly one numeric value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return float(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def fetch_investment_portfolio_amount(
    *,
    year: int,
    measurement: Literal["period_end", "average"],
) -> float:
    """Return the investment-securities portfolio amount (in **millions** USD).

    Parameters
    ----------
    year : int
        Calendar year to look up, e.g. ``2013``.
    measurement : {"period_end", "average"}
        Which column of the original report to retrieve.

    Returns
    -------
    float
        Amount expressed in **millions** of US dollars.
    """
    sql = (
        "SELECT amount_millions FROM investment_portfolio "
        "WHERE year = ? AND measurement = ?"
    )
    return _query_single_value(sql, (year, measurement))


def convert_millions_to_billions(amount_millions: float) -> float:
    """Utility tool to convert an amount from millions to billions (1e3 factor).

    Having this as a separate tool forces the agent to perform at least one
    intermediate reasoning step instead of doing the arithmetic silently in the
    scratch-pad.
    """
    return amount_millions / 1_000.0


def fetch_htm_balance(year: int) -> float:
    """Return the held-to-maturity (HTM) balance for the given year in **billions** USD."""
    sql = "SELECT amount_billions FROM htm_balances WHERE year = ?"
    return _query_single_value(sql, (year,))
