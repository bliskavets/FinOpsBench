from __future__ import annotations

"""Proxy module that exposes the public *augmented* finance-DB helpers as
*smolagents* Tools so that `agent_runner.py` can import a single `TOOLS` list
and immediately use them.

The wrappers merely delegate to the real implementation in `tools_augmented`.
A small safety-net ensures that the augmented SQLite database exists before
any tool call is executed, thereby preventing runtime failures when the agent
is executed in a fresh environment.
"""

from typing import List, Optional
import os
import sqlite3

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Import the REAL business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_dates,
    list_categories_with_unrecognized_balance,
    list_award_codes_by_category,
    describe_award_code,
    get_unrecognized_compensation,
    get_recognized_compensation,
)

# ---------------------------------------------------------------------------
#  Ensure the synthetic *augmented* database exists so that tool calls work.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_database

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _ensure_augmented_db() -> None:
    """Create the **augmented** SQLite DB if it is missing or incomplete."""

    needs_regen = False

    if not os.path.exists(DB_PATH):
        needs_regen = True
    else:
        try:
            with sqlite3.connect(DB_PATH) as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT 1 FROM sqlite_master WHERE name='unrecognized_compensation' AND type='table';"
                )
                if cur.fetchone() is None:
                    # File exists but contains the *minimal* schema only.
                    needs_regen = True
        except sqlite3.Error:
            # Corrupt database – recreate.
            needs_regen = True

    if needs_regen:
        create_augmented_database(DB_PATH)


# Run the check eagerly so that the DB is present before any tool call.
_ensure_augmented_db()

# ---------------------------------------------------------------------------
#  smolagents Tool wrapper functions
# ---------------------------------------------------------------------------


@_make_tool
def list_reporting_dates_tool() -> List[str]:
    """Return every reporting period available as ISO-date strings.

    Returns:
        List[str]: Sorted list of dates, e.g. ["2009-12-31", "2010-12-31"].
    """

    return list_reporting_dates()


@_make_tool
def list_categories_with_unrecognized_balance_tool(as_of_date: str) -> List[str]:
    """List award *categories* that still have **unrecognised** compensation.

    Args:
        as_of_date (str): Reporting date in ISO format (``YYYY-MM-DD``).

    Returns:
        List[str]: Categories such as "RSRS", "RPSRS", "OPTIONS".
    """

    return list_categories_with_unrecognized_balance(as_of_date)


@_make_tool
def list_award_codes_by_category_tool(category: str) -> List[str]:
    """Return the award **codes** that belong to a category.

    Args:
        category (str): High-level category, e.g. "RSRS".

    Returns:
        List[str]: Codes like ["RSRS2011", "RSRS2010"].
    """

    return list_award_codes_by_category(category)


@_make_tool
def describe_award_code_tool(code: str) -> str:
    """Provide a human-readable description for an award code.

    Args:
        code (str): Award code such as "RPSRS_CONV".

    Returns:
        str: Textual description stored in the database.
    """

    return describe_award_code(code)


@_make_tool
def get_unrecognized_compensation_tool(as_of_date: str, code: str) -> Optional[float]:
    """Fetch *unrecognised* compensation amount for an award.

    Args:
        as_of_date (str): Reporting date in ISO format (``YYYY-MM-DD``).
        code (str): Specific award code.

    Returns:
        Optional[float]: Amount in **millions of USD**, or ``None`` if absent.
    """

    return get_unrecognized_compensation(as_of_date, code)


@_make_tool
def get_recognized_compensation_tool(as_of_date: str, code: str) -> Optional[float]:
    """Return *recognised* compensation amount (usually not required).

    Args:
        as_of_date (str): Reporting date in ISO format.
        code (str): Award code.

    Returns:
        Optional[float]: Recognised compensation in millions of USD, or ``None``.
    """

    return get_recognized_compensation(as_of_date, code)


# ---------------------------------------------------------------------------
#  List of tools exposed to the agent_runner script
# ---------------------------------------------------------------------------
TOOLS = [
    list_reporting_dates_tool,
    list_categories_with_unrecognized_balance_tool,
    list_award_codes_by_category_tool,
    describe_award_code_tool,
    get_unrecognized_compensation_tool,
    get_recognized_compensation_tool,  # distractor; still exposed
]