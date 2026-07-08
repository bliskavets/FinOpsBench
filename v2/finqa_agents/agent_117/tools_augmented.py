"""Augmented set of high-level tools exposing *selected* views on the
synthetic_finance.db database created by synthetic_db_generator_augmented.py.

Tools are purposely designed so that answering the target question (the pre-tax
unrealised gain for a specific equity) requires **several hops**:

1. Locate the right company → obtain its internal id.
2. Retrieve the historical acquisition cost (cost basis) for that id.
3. Retrieve the most recent fair-value measurement for the same id.
4. Do the arithmetic in the agent (or call the helper below).

Additional, non-essential helper/distractor tools are also provided to increase
surface area and potential reasoning depth.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Dict, Any, Optional, Tuple

# -----------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# -----------------------------------------------------------------------------
_DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:  # pragma: no cover
    """Return a read/write connection to the sqlite db (auto-commits are disabled)."""
    return sqlite3.connect(db_path or _DEFAULT_DB_PATH)


# -----------------------------------------------------------------------------
# Public tool functions (will be registered with the agent)
# -----------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the full list of company names available in the database (alphabetical)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM companies ORDER BY name ASC")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def search_company(keyword: str) -> List[Tuple[int, str]]:
    """Find companies whose name contains the *keyword* (case-insensitive).

    Returns a list of (company_id, company_name) tuples ordered alphabetically.
    """
    kw = f"%{keyword.strip().lower()}%"
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, name FROM companies
        WHERE LOWER(name) LIKE ?
        ORDER BY name
        """,
        (kw,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_cost_basis(company_id: int) -> float:
    """Return *cost basis* (in millions) for the equity_position of *company_id*.

    If multiple positions existed the earliest (first acquisition_date) one is
    considered the long-held strategic stake, which matches the scenario.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cost_basis_mil
        FROM equity_positions
        WHERE company_id = ?
        ORDER BY acquisition_date ASC
        LIMIT 1
        """,
        (company_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No equity position found for company_id={company_id}.")
    return row[0]


def get_latest_fair_value(company_id: int) -> float:
    """Return the *most recent* fair value (in millions) for the given company_id."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fair_value_mil
        FROM valuations
        WHERE company_id = ?
        ORDER BY valuation_date DESC
        LIMIT 1
        """,
        (company_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No valuation found for company_id={company_id}.")
    return row[0]

# -----------------------------------------------------------------------------
# Helper / distractor tools (not required but may be used by agents)
# -----------------------------------------------------------------------------

def get_unrealized_gain_net_of_tax(company_id: int, as_of: str = "2012-12-31") -> float:
    """Return the unrealised gain *net of tax* (in millions) for a given company_id.

    Provided mainly as a distractor – it is **not** the pre-tax figure requested
    in the question.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT unrealized_gain_net_of_tax_mil
        FROM tax_metrics
        WHERE company_id = ? AND metric_date = ?
        LIMIT 1
        """,
        (company_id, as_of),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Tax metric not found for given inputs.")
    return row[0]


def list_market_indices() -> List[str]:
    """Return names of the market indices stored (purely informational)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT index_name FROM market_indices ORDER BY index_name")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_index_level(index_name: str, on_date: str = "2012-12-31") -> float:
    """Return the closing level of a *market index* on a specific date (noise tool)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT index_level
        FROM market_indices
        WHERE index_name = ? AND observation_date = ?
        LIMIT 1
        """,
        (index_name, on_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Index level not found for given inputs.")
    return row[0]


# -----------------------------------------------------------------------------
# Convenience maths helper (optional; can be skipped by agent)
# -----------------------------------------------------------------------------

def compute_difference(minuend: float, subtrahend: float) -> float:
    """Return *minuend – subtrahend* (tiny math helper)."""
    return minuend - subtrahend
