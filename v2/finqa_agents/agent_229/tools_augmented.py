#!/usr/bin/env python3
"""
tools_augmented.py

A richer collection of *tool* abstractions that sit on top of the
augmented SQLite database produced by ``synthetic_db_generator_augmented.py``.
Each public function in this file is intentionally small-scoped and
self-describing so that an agent has to chain multiple calls to obtain
the final answer.

The schema the tools operate on (recap):

    financial_statements(id PK, year, statement_type)
    statement_line_items(id PK, fs_id FK, line_item, amount_usd)

The **useful** path to solve the task (percentage change in the
Allowance – Uncollectible (EOY) between 2003 and 2004) is:

    1. fs_id_2003 = get_statement_id(2003, "Balance Sheet")
    2. fs_id_2004 = get_statement_id(2004, "Balance Sheet")
    3. val_2003   = fetch_line_item_amount(fs_id_2003,
                                          "Allowance – Uncollectible (EOY)")
    4. val_2004   = fetch_line_item_amount(fs_id_2004,
                                          "Allowance – Uncollectible (EOY)")
    5. answer     = calculate_percentage_change(val_2003, val_2004)

To make the environment more challenging we also expose several
*distractor* helpers that deal with other line items or statement types.
Agents that pick the wrong tools/arguments will get irrelevant numbers.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Union

###############################################################################
# Internal DB helper (NOT exported as a tool directly)
###############################################################################

DEFAULT_DB_PATH = (
    Path(__file__).with_suffix(".db").with_name("synthetic_finance.db")
)


def _get_db_connection() -> sqlite3.Connection:
    db_path = Path(os.getenv("FINANCE_DB_PATH", DEFAULT_DB_PATH))
    if not db_path.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {db_path}. "
            "Run synthetic_db_generator_augmented.py first or set FINANCE_DB_PATH."
        )
    return sqlite3.connect(db_path)

###############################################################################
#  Public tool definitions                                                   #
###############################################################################


def list_financial_statement_types(year: int) -> List[str]:
    """Return all statement types (e.g., Balance Sheet, Income Statement)
    available for a given *year*.  Useful for discovery.
    """
    query = "SELECT DISTINCT statement_type FROM financial_statements WHERE year = ?"
    with _get_db_connection() as conn:
        cur = conn.execute(query, (year,))
        return [row[0] for row in cur.fetchall()]


def get_statement_id(year: int, statement_type: str) -> int:
    """Return the primary-key id of *statement_type* for *year*.

    Example:  get_statement_id(2004, "Balance Sheet") -> 2 (synthetic)
    """
    query = (
        "SELECT id FROM financial_statements "
        "WHERE year = ? AND statement_type = ? LIMIT 1"
    )
    with _get_db_connection() as conn:
        cur = conn.execute(query, (year, statement_type))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No statement found for year {year} and type '{statement_type}'."
            )
        return int(row[0])


def list_line_items(fs_id: int) -> List[str]:
    """Return a list of *line_item* names present in the statement with id *fs_id*.
    This lets an agent inspect what information a statement contains.
    """
    query = "SELECT line_item FROM statement_line_items WHERE fs_id = ?"
    with _get_db_connection() as conn:
        cur = conn.execute(query, (fs_id,))
        return [row[0] for row in cur.fetchall()]


def fetch_line_item_amount(fs_id: int, line_item: str) -> float:
    """Return the *amount_usd* for a specific *line_item* within the statement
    identified by *fs_id*.

    Example:  fetch_line_item_amount(2, "Cash and Cash Equivalents") -> 1110.0
    """
    query = (
        "SELECT amount_usd FROM statement_line_items "
        "WHERE fs_id = ? AND line_item = ? LIMIT 1"
    )
    with _get_db_connection() as conn:
        cur = conn.execute(query, (fs_id, line_item))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"Line item '{line_item}' not found in statement id {fs_id}."
            )
        return float(row[0])

###############################################################################
#  Convenience maths helper (also a tool)                                    #
###############################################################################


def calculate_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> str:
    """Compute percentage change from *old_value* to *new_value*.

    The result is rounded to the nearest whole percent and formatted with a
    sign, e.g. "-24%", "+7%", "0%".
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero to compute percentage change.")
    change = (new_value - old_value) / old_value * 100.0
    change_rounded = int(round(change))
    sign = "" if change_rounded < 0 else "+"
    return f"{sign}{change_rounded}%"

###############################################################################
#  EXTRA / DISTRACTOR TOOLS (not required for the correct path)              #
###############################################################################


def get_total_assets(year: int) -> float:
    """Return the "Total Assets" figure for *year* from the Balance Sheet.
    This is **not** required to solve the main task but can distract an agent.
    """
    fs_id = get_statement_id(year, "Balance Sheet")
    return fetch_line_item_amount(fs_id, "Total Assets")


def get_revenue(year: int) -> float:
    """Return the Revenue from the Income Statement for *year* (distractor)."""
    fs_id = get_statement_id(year, "Income Statement")
    return fetch_line_item_amount(fs_id, "Revenue")
