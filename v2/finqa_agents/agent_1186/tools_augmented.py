#!/usr/bin/env python3
"""
tools_augmented.py
------------------
Higher-level domain tools that sit on top of the *augmented* synthetic
finance database (created by `synthetic_db_generator_augmented.py`).
Every function defined here is a *tool* that an autonomous agent can
invoke.  Functions are deliberately kept small and atomic so that an
agent must chain several of them together to solve the target task
(percent change in unrecognised tax benefits for Aon, 2008 → 2009).

The API surface includes a few distraction / decoy tools whose output is
irrelevant for the final answer – they exist solely to increase the
branching factor of the search space.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helper – obtaining a DB connection
# ---------------------------------------------------------------------------
_DB_FILENAME = "synthetic_finance.db"

def _connect(db_path: Union[str, Path] = _DB_FILENAME):
    """Return a NEW sqlite3 connection to the augmented synthetic DB."""
    return sqlite3.connect(str(db_path))

# ---------------------------------------------------------------------------
# Core tools (useful for the ground-truth reasoning chain)
# ---------------------------------------------------------------------------

def get_company_id_by_name(company_name: str) -> int:
    """Return the *company_id* that corresponds to *company_name*.

    Parameters
    ----------
    company_name : str
        Canonical legal name of the company (e.g. "Aon").

    Raises
    ------
    ValueError
        If the company is not present in the database.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT company_id FROM companies WHERE name = ?
            """,
            (company_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company not found: {company_name}")
        return int(row[0])

def get_quarterly_tax_benefit_balance(company_id: int, year: int, quarter: int) -> float:
    """Return the quarter-end balance of unrecognised tax benefits.

    The figure is expressed in *millions* of USD.
    """
    if quarter not in {1, 2, 3, 4}:
        raise ValueError("quarter must be 1, 2, 3 or 4")

    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance_million_usd
              FROM tax_benefit_quarterly
             WHERE company_id = ? AND year = ? AND quarter = ?
            """,
            (company_id, year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No tax-benefit data for company_id={company_id}, year={year}, quarter={quarter}"
            )
        return float(row[0])

def compute_percentage_change(previous_value: float, current_value: float) -> float:
    """Compute (current − previous) / previous × 100.

    A negative result denotes a decrease.
    """
    if previous_value == 0:
        raise ZeroDivisionError("previous_value cannot be zero")
    return (current_value - previous_value) / previous_value * 100.0

def format_as_percent(value: float, decimals: int = 1) -> str:
    """Return *value* formatted like "-10.5%" with the desired precision."""
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(value)

# ---------------------------------------------------------------------------
# Supplementary / decoy tools (increase search space; **not** needed but valid)
# ---------------------------------------------------------------------------

def list_companies() -> List[Tuple[int, str, str]]:
    """Return a list of all companies in the DB as (id, name, ticker)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT company_id, name, ticker FROM companies ORDER BY company_id;")
        return [(int(cid), n, t) for cid, n, t in cur.fetchall()]

def get_yearly_average_tax_benefit(company_id: int, year: int) -> float:
    """Return the arithmetic mean of the four quarterly balances for a given year."""
    balances: List[float] = []
    for q in range(1, 5):
        balances.append(get_quarterly_tax_benefit_balance(company_id, year, q))
    return sum(balances) / 4.0

def get_company_name_by_ticker(ticker: str) -> str:
    """Map an exchange ticker (e.g. "AON") to the company legal name."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies WHERE ticker = ?;", (ticker,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Ticker not found: {ticker}")
        return row[0]
