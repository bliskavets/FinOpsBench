"""tools_augmented.py

Augmented tool layer that matches the richer schema created by
`synthetic_db_generator_augmented.py`.

The design goals are:
1. Preserve the **essential** path to the correct answer while forcing an
   agent to chain together **three or more tool calls**.
2. Provide distracting/alternative tools that are *plausible* but not
   necessary, thereby increasing the search space for the agentic solver.
3. Shield the raw SQL & schema – each exposed function is a small, human
   readable capability that can be invoked independently by the agent.

All public-facing helpers are collected in the `__all__` list so that an
orchestration layer can discover them easily.
"""

from __future__ import annotations

import sqlite3
from math import ceil
from typing import Dict, List, Tuple

################################################################################
# Internal helpers (NOT exposed as tools) ######################################
################################################################################

_DB_PATH = "synthetic_finance.db"


def _fetch_one(sql: str, params: Tuple) -> Tuple:
    """Return a single row; raise if nothing is found."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No result for query: {sql} | params={params}")
        return row


def _fetch_all(sql: str, params: Tuple) -> List[Tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()


################################################################################
# Exposed tools ################################################################
################################################################################

# --- Category helpers ---------------------------------------------------------

def list_all_categories() -> List[str]:
    """Return a list of all financing categories stored in the database."""
    rows = _fetch_all("SELECT name FROM categories ORDER BY name;", tuple())
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Return the surrogate key (integer id) for a category name."""
    (cid,) = _fetch_one("SELECT id FROM categories WHERE name = ?;", (category_name,))
    return int(cid)


# --- Year helpers -------------------------------------------------------------

def get_year_id(year: int) -> int:
    """Translate a calendar year to its dimension‐table id."""
    (yid,) = _fetch_one("SELECT id FROM years WHERE year = ?;", (year,))
    return int(yid)


# --- Accounting-method helpers -------------------------------------------------

def get_method_id(method_code: str) -> int:
    """Return the id for a given accounting-method code (e.g. "FV")."""
    (mid,) = _fetch_one(
        "SELECT id FROM accounting_methods WHERE method_code = ?;", (method_code,)
    )
    return int(mid)


def list_accounting_methods() -> Dict[str, str]:
    """Map method_code → description."""
    rows = _fetch_all("SELECT method_code, description FROM accounting_methods;", tuple())
    return {code: desc for code, desc in rows}


# --- Balance retrieval --------------------------------------------------------

def get_total_balance_million(year: int, category_name: str) -> float:
    """Return the *total* year-end balance in **millions** of USD."""
    yid = get_year_id(year)
    cid = get_category_id(category_name)
    (amt,) = _fetch_one(
        "SELECT amount_million FROM balances WHERE year_id = ? AND category_id = ?;",
        (yid, cid),
    )
    return float(amt)


def get_balance_component(year: int, category_name: str, method_code: str) -> Tuple[float, str]:
    """Return (amount, unit) for a specific accounting method.

    Example: `get_balance_component(2010, "securities purchased under resale agreements", "FV")`
    could return `(20.3, "billion")`.
    """
    yid = get_year_id(year)
    cid = get_category_id(category_name)

    (bal_id,) = _fetch_one(
        "SELECT id FROM balances WHERE year_id = ? AND category_id = ?;", (yid, cid)
    )
    mid = get_method_id(method_code)

    (amt, unit) = _fetch_one(
        "SELECT amount, unit FROM balance_components WHERE balance_id = ? AND method_id = ?;",
        (bal_id, mid),
    )
    return float(amt), unit


def list_balance_components(year: int, category_name: str) -> List[Tuple[str, float, str]]:
    """Return a list of (method_code, amount, unit) for a given year & category."""
    yid = get_year_id(year)
    cid = get_category_id(category_name)
    (bal_id,) = _fetch_one(
        "SELECT id FROM balances WHERE year_id = ? AND category_id = ?;", (yid, cid)
    )
    rows = _fetch_all(
        """
        SELECT am.method_code, bc.amount, bc.unit
        FROM balance_components bc
        JOIN accounting_methods am ON am.id = bc.method_id
        WHERE bc.balance_id = ?;
        """,
        (bal_id,),
    )
    return [(code, float(amount), unit) for code, amount, unit in rows]


# --- Unit converters / rounding helpers --------------------------------------

def convert_million_to_billion(amount_million: float) -> float:
    """Convert *million* → *billion* (divide by 1 000)."""
    return amount_million / 1_000.0


def convert_unit(amount: float, from_unit: str, to_unit: str) -> float:
    """Generic unit converter between "million" and "billion"."""
    if from_unit == to_unit:
        return amount
    if {from_unit, to_unit} == {"million", "billion"}:
        return amount / 1_000.0 if from_unit == "million" else amount * 1_000.0
    raise ValueError(f"Unsupported unit conversion: {from_unit} → {to_unit}")


def round_up_to_tenth(amount_billion: float) -> float:
    """Round *up* to the next 0.1 billion (ceil on first decimal)."""
    return ceil(amount_billion * 10) / 10.0


################################################################################
# Public tool registry #########################################################
################################################################################

__all__ = [
    # Category / year / method discovery
    "list_all_categories",
    "get_category_id",
    "get_year_id",
    "list_accounting_methods",
    "get_method_id",
    # Balances
    "get_total_balance_million",
    "get_balance_component",
    "list_balance_components",
    # Conversion helpers
    "convert_million_to_billion",
    "convert_unit",
    "round_up_to_tenth",
]