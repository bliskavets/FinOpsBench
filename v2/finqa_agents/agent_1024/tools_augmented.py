#!/usr/bin/env python3
"""
tools_augmented.py

An **extended** set of tools that operates on the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

The information relevant to the task (SG&A Rent Expense for 2014 & 2015)
now resides in a relational schema that requires several reasoning steps to
reach.  Therefore, the public API intentionally encourages multi-hop
interaction: an agent usually has to (1) discover the proper category/type
names, (2) resolve them to internal IDs, (3) pull the numeric values and
finally (4) perform the arithmetic.

All public callables are considered *tools* and are included in __all__ so
that an evaluation harness can easily expose them to an LLM agent.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Any

_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at '{_DB_PATH}', but the file does not exist. "
            "Did you run the augmented DB generator?"
        )
    return sqlite3.connect(_DB_PATH.as_posix())


def _fetch_one(query: str, params: Tuple[Any, ...]) -> Any:
    with _get_conn() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in the database.")
        return row[0]


def _fetch_all(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple[Any, ...]]:
    with _get_conn() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Publicly exposed TOOLS
# ---------------------------------------------------------------------------

def list_expense_categories() -> List[str]:
    """Return all available *expense category* names in alphabetical order."""
    rows = _fetch_all(
        "SELECT category_name FROM expense_category ORDER BY category_name;"
    )
    return [r[0] for r in rows]


def list_expense_types() -> List[str]:
    """Return all available *expense type* names (e.g., SG&A, COGS, …)."""
    rows = _fetch_all(
        "SELECT type_name FROM expense_type ORDER BY type_name;"
    )
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Translate a human-readable *category* name into its internal ID."""
    query = "SELECT category_id FROM expense_category WHERE category_name = ?;"
    return int(_fetch_one(query, (category_name,)))


def get_type_id(type_name: str) -> int:
    """Translate a human-readable *expense type* name into its internal ID."""
    query = "SELECT type_id FROM expense_type WHERE type_name = ?;"
    return int(_fetch_one(query, (type_name,)))


def get_years_for_category_type(category_id: int, type_id: int) -> List[int]:
    """Return a sorted list of fiscal years that exist for the given
    (category_id, type_id) combination in *expense_records*."""
    query = (
        "SELECT DISTINCT fiscal_year FROM expense_records "
        "WHERE category_id = ? AND type_id = ? ORDER BY fiscal_year;"
    )
    rows = _fetch_all(query, (category_id, type_id))
    return [int(r[0]) for r in rows]


def get_expense_amount_million(category_id: int, type_id: int, year: int) -> float:
    """Return the *amount_million* for the specified (category, type, year).

    The value represents millions of USD, e.g., 59.0 ⇒ 59,000,000 USD.
    """
    query = (
        "SELECT amount_million FROM expense_records "
        "WHERE category_id = ? AND type_id = ? AND fiscal_year = ?;"
    )
    return float(_fetch_one(query, (category_id, type_id, year)))


def convert_million_to_dollars(amount_million: float) -> float:
    """Convert a figure expressed in *millions of USD* to *raw USD*.

    For example, 59.0 → 59000000.0.  Mostly a convenience / distraction tool."""
    return amount_million * 1_000_000


def calculate_percentage_change(original: float, new: float, decimals: int = 0) -> str:
    """Return the percentage change from *original* to *new*.

    The result is rounded to *decimals* decimal places and formatted with a
    trailing percent sign, e.g., "41%".
    """
    if original == 0:
        raise ZeroDivisionError("Cannot compute percentage change from 0.")
    change = (new - original) / original * 100
    fmt = f"{{:.{decimals}f}}%" if decimals else "{:.0f}%"
    return fmt.format(round(change, decimals))


# Exported tool list
__all__ = [
    "list_expense_categories",
    "list_expense_types",
    "get_category_id",
    "get_type_id",
    "get_years_for_category_type",
    "get_expense_amount_million",
    "convert_million_to_dollars",
    "calculate_percentage_change",
]