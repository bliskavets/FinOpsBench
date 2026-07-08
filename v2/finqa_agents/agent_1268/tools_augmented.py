"""tools_augmented.py
=======================
A richer toolset built on top of the **augmented** synthetic_finance.db that
was produced by `synthetic_db_generator_augmented.py`.

The tables now look like this (simplified reminder):
    investments(investment_id, name, security_liquidity, accounting_method)
    investment_positions(investment_id, fiscal_year, closing_amount_thousands)
    annual_impairments(impairment_id, investment_id, fiscal_year, charge_thousands)

The question of interest revolves around *cost-method* equity investments in
*non-publicly traded* securities.  Those are stored as **two** separate
investment_ids whose yearly amounts need to be **aggregated** before the net
change between 2008 and 2009 can be calculated.  The tools offered below are
purposefully low-level so that an agent has to compose several of them (multi
hop) to get to the final figure.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a sqlite3 connection to the finance DB (read-only for practical
    purposes).  Raises FileNotFoundError if the DB is missing."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance DB not found at '{DB_PATH}'. Run the generator first."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# TOOLS – these functions are what the agent can call
# ---------------------------------------------------------------------------

# 1. Discovery helpers -------------------------------------------------------

def list_all_investments() -> List[int]:
    """Return *all* investment_id values present in the DB in ascending order."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT investment_id FROM investments ORDER BY investment_id;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def filter_investments(liquidity: str | None = None,
                       accounting_method: str | None = None) -> List[int]:
    """Return investment_ids that match the optional filter criteria.  Any
    criterion left to *None* is ignored (acts as a wildcard).

    Example
    -------
    • `filter_investments(liquidity="non_publicly_traded", accounting_method="cost")`
        → IDs of cost-method equity investments in non-publicly traded securities.
    """
    criteria = []
    params: List[str] = []
    if liquidity is not None:
        criteria.append("security_liquidity = ?")
        params.append(liquidity)
    if accounting_method is not None:
        criteria.append("accounting_method = ?")
        params.append(accounting_method)

    where_clause = " AND ".join(criteria) if criteria else "1=1"
    query = f"SELECT investment_id FROM investments WHERE {where_clause} ORDER BY investment_id;"

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    ids = [row[0] for row in cur.fetchall()]
    conn.close()
    return ids


def get_investment_attributes(investment_id: int) -> Tuple[str, str]:
    """Return a tuple `(security_liquidity, accounting_method)` for the given
    investment_id.  Raises ValueError if the id is unknown."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT security_liquidity, accounting_method FROM investments WHERE investment_id = ?;",
        (investment_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"investment_id {investment_id} does not exist.")
    return row[0], row[1]

# 2. Position data -----------------------------------------------------------

def list_fiscal_years_for_investment(investment_id: int) -> List[int]:
    """Return all fiscal years for which we have a closing amount for the given
    investment."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT fiscal_year FROM investment_positions WHERE investment_id = ? ORDER BY fiscal_year;",
        (investment_id,),
    )
    years = [r[0] for r in cur.fetchall()]
    conn.close()
    return years


def get_closing_amount(investment_id: int, fiscal_year: int) -> int:
    """Return the *closing_amount_thousands* for a specific (investment_id, fiscal_year).
    Raises ValueError if the combination is not present."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT closing_amount_thousands FROM investment_positions WHERE investment_id = ? AND fiscal_year = ?;",
        (investment_id, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No position found for investment_id {investment_id} in fiscal year {fiscal_year}."
        )
    return row[0]

# 3. Simple arithmetic helpers ----------------------------------------------

def sum_amounts(amounts: List[int]) -> int:
    """Return the arithmetic sum of the provided numeric list."""
    return sum(amounts)


def compute_difference(newer_amount: int, older_amount: int) -> int:
    """Return `newer_amount − older_amount` (can be negative)."""
    return newer_amount - older_amount

# 4. Noise-adding but potentially distracting tool --------------------------

def get_annual_impairment_charge(investment_id: int, fiscal_year: int) -> int:
    """Return the impairment charge (in thousands) for a specific investment & year.
    If no impairment exists, returns 0.  This tool is *not* required to answer
    the main question but is provided to increase the branching factor of the
    tool-use search space."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT charge_thousands FROM annual_impairments WHERE investment_id = ? AND fiscal_year = ?;",
        (investment_id, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else 0
