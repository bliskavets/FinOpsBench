#!/usr/bin/env python3
"""tool_proxy.py

This file exposes the domain-specific helper functions from *tools_augmented.py*
as **smolagents** tool objects so that they can be consumed by *agent_runner.py*.

Requirements:
1.  Build the augmented SQLite database *before* any tool that touches it is
    imported.  We replicate the lightweight guard that exists in *agent.py* so
    that the DB is always present and has the correct schema.
2.  Wrap every public function with the `@_make_tool` decorator provided by
    *smolagents*.  The wrapper docstrings include explicit *Args*/ *Returns*
    sections so that `smolagents` can derive a JSON-Schema automatically.
3.  Export a list `TOOLS` that contains **all** wrapped functions in the order
    expected by *agent_runner.py*.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Optional

from smolagents.tools import tool as _make_tool  # decorator

# ---------------------------------------------------------------------------
# 0️⃣  Ensure the augmented synthetic database exists ------------------------
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database as _create_augmented_db

_DB_PATH = Path(os.getenv("FINANCE_DB", "synthetic_finance.db"))

def _ensure_augmented_db() -> None:
    """Create / rebuild the augmented DB if it does not conform to the schema."""
    needs_rebuild = False
    if not _DB_PATH.exists():
        needs_rebuild = True
    else:
        try:
            with sqlite3.connect(_DB_PATH) as conn:
                cur = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='accounts' LIMIT 1;"
                )
                if cur.fetchone() is None:
                    needs_rebuild = True
        except sqlite3.DatabaseError:
            needs_rebuild = True  # corrupted or non-SQLite file

    if needs_rebuild:
        _create_augmented_db(_DB_PATH)

# Execute the guard immediately so subsequent imports succeed
_ensure_augmented_db()

# ---------------------------------------------------------------------------
# 1️⃣  Import domain functions ----------------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_account_id,
    get_account_amount,
    list_current_liability_accounts,
    sum_account_amounts,
    calculate_percentage,
    list_accounts_by_type,  # distractor
    get_notes_for_year,     # distractor
    get_long_term_debt_amount,
)

# ---------------------------------------------------------------------------
# 2️⃣  Tool wrappers --------------------------------------------------------
# ---------------------------------------------------------------------------

@_make_tool
def get_account_id_tool(account_name: str) -> int:
    """Return the internal identifier of a balance-sheet account.

    Args:
        account_name: The exact name of the account (case-insensitive).

    Returns:
        The integer *account_id* used inside the database.
    """
    return get_account_id(account_name)


@_make_tool
def get_account_amount_tool(account_identifier: int | str, fiscal_year: int) -> float:
    """Return the monetary amount associated with an account in a given year.

    Args:
        account_identifier: Either the *account_id* (int) or the account name (str).
        fiscal_year: The fiscal year for which the amount is requested (e.g., 2013).

    Returns:
        Amount in millions of USD for the specified account and year.
    """
    return get_account_amount(account_identifier, fiscal_year)


@_make_tool
def list_current_liability_accounts_tool() -> List[tuple]:
    """List all accounts that are classified as *current liabilities*.

    Returns:
        A list of `(account_id, account_name)` tuples ordered by *account_id*.
    """
    return list_current_liability_accounts()


@_make_tool
def sum_account_amounts_tool(account_ids: List[int], fiscal_year: int) -> float:
    """Sum the amounts of several accounts for a given fiscal year.

    Args:
        account_ids: List of *account_id* integers to be aggregated.
        fiscal_year: Fiscal year over which to aggregate the values.

    Returns:
        Combined amount (in millions) of all specified accounts for the year.
    """
    return sum_account_amounts(account_ids, fiscal_year)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Express a ratio as a formatted percentage string.

    Args:
        numerator: The numerator of the ratio.
        denominator: The denominator of the ratio (must not be zero).
        decimals: Number of decimal places to include in the output (default = 1).

    Returns:
        Percentage formatted as a string (e.g., "47.1%").
    """
    return calculate_percentage(numerator, denominator, decimals)


@_make_tool
def get_long_term_debt_amount_tool(fiscal_year: int) -> float:
    """Return the company’s long-term debt amount for a specified year.

    Args:
        fiscal_year: Year for which the long-term debt amount is requested.

    Returns:
        Long-term debt (in millions of USD) for *fiscal_year*.
    """
    return get_long_term_debt_amount(fiscal_year)

# ---- Distractor tools -----------------------------------------------------

@_make_tool
def list_accounts_by_type_tool(account_type: str) -> List[str]:
    """List all account names for a given account type (asset, liability …).

    Args:
        account_type: The account type to filter by (case-insensitive).

    Returns:
        Alphabetically sorted list of account names belonging to the type.
    """
    return list_accounts_by_type(account_type)


@_make_tool
def get_notes_for_year_tool(fiscal_year: int) -> List[str]:
    """Fetch narrative disclosure notes for a particular fiscal year.

    Args:
        fiscal_year: The year whose notes should be returned.

    Returns:
        A list of note strings in the original filing order.
    """
    return get_notes_for_year(fiscal_year)

# ---------------------------------------------------------------------------
# 3️⃣  Export list expected by *agent_runner.py* ----------------------------
# ---------------------------------------------------------------------------
TOOLS = [
    get_account_id_tool,
    get_account_amount_tool,
    list_current_liability_accounts_tool,
    sum_account_amounts_tool,
    calculate_percentage_tool,
    get_long_term_debt_amount_tool,
    # Distractors to widen the action space
    list_accounts_by_type_tool,
    get_notes_for_year_tool,
]
