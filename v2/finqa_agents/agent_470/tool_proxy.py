from __future__ import annotations

"""tool_proxy.py – wraps the low-level helpers contained in tools_augmented.py
so that they can be consumed by HuggingFace's *smolagents* framework.

The file exports a list called ``TOOLS`` whose elements are callables already
wrapped with the ``@smolagents.tools.tool`` decorator.  agent_runner.py imports
this list to build the ToolCallingAgent.
"""

###############################################################################
# 1️⃣  House-keeping – make sure the SQLite database exists
###############################################################################

import os
import sqlite3
import sys
from pathlib import Path
from typing import Dict, List, Optional

import synthetic_db_generator_augmented as _db_generator

_DB_PATH: str = "synthetic_finance.db"  # must match tools_augmented.DB_PATH


def _db_has_augmented_schema(db_path: str = _DB_PATH) -> bool:
    """Return True iff the SQLite file contains the *augmented* schema.

    We detect this by checking for the presence of table
    ``income_statement_items`` introduced by the augmented generator.
    """
    if not Path(db_path).exists():
        return False
    try:
        with sqlite3.connect(db_path) as conn:
            cur = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='income_statement_items';"
            )
            return cur.fetchone() is not None
    except sqlite3.Error:
        return False


def _ensure_database(db_path: str = _DB_PATH) -> None:  # noqa: D401
    """Create (or recreate) the augmented SQLite database if needed."""
    if _db_has_augmented_schema(db_path):
        return  # DB already in the correct state

    # Either the DB is missing or has the wrong schema – regenerate it.
    if Path(db_path).exists():
        Path(db_path).unlink()  # remove stale / incompatible file

    argv_backup: List[str] = sys.argv[:]
    try:
        # The generator's CLI expects --output <path>
        sys.argv = [
            "synthetic_db_generator_augmented.py",
            "--output",
            db_path,
        ]
        _db_generator.main()
    finally:
        sys.argv = argv_backup


# Make sure the DB is present as soon as this module is imported so that any
# subsequent tool invocation succeeds without further checks.
_ensure_database()

###############################################################################
# 2️⃣  Import the *raw* helper functions we will expose as smolagent tools
###############################################################################

from tools_augmented import (  # noqa: E402 – after DB set-up for safety
    list_companies,
    list_annual_years,
    get_annual_segment_breakdown,
    sum_values,
    compute_percent_change,
    get_quarterly_total_revenue,  # distractor
)

from smolagents.tools import tool as _make_tool  # type: ignore  # decorator

###############################################################################
# 3️⃣  Thin wrappers with rich doc-strings – required by smolagents
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of company names present in the DB."""

    return list_companies()


@_make_tool
def list_annual_years_tool(company_name: str) -> List[int]:
    """Return the fiscal years for which *annual* data exists for ``company_name``.

    Args:
        company_name: Exact name of the company (case sensitive).
    Returns:
        List of fiscal years (integers) sorted ascending.
    """

    return list_annual_years(company_name)


@_make_tool
def get_annual_segment_breakdown_tool(company_name: str, fiscal_year: int) -> Dict[str, float]:
    """Return the product/service revenue breakdown for a given company & year.

    Args:
        company_name: e.g. "Illumina, Inc."
        fiscal_year: 4-digit fiscal year (e.g. 2006).
    Returns:
        Dictionary mapping segment names (str) to values (float, thousands USD).
    """

    return get_annual_segment_breakdown(company_name, fiscal_year)


@_make_tool
def sum_values_tool(values: List[float]) -> float:
    """Compute the arithmetic sum of a list of numbers.

    Args:
        values: List of numeric values (int or float).
    Returns:
        Sum as float.
    """

    return sum_values(values)


@_make_tool
def compute_percent_change_tool(new_value: float, old_value: float, precision: int = 1) -> float:
    """Calculate percentage change from ``old_value`` to ``new_value``.

    Formula: ``((new_value − old_value) / old_value) * 100``

    Args:
        new_value: Later period figure.
        old_value: Earlier period figure (denominator).
        precision: Digits after the decimal point (default 1).
    Returns:
        Percent change rounded to the requested precision.
    """

    return compute_percent_change(new_value, old_value, precision)


# ---------------------------------------------------------------------------
#  Optional / distractor tool – mentioned in the system prompt
# ---------------------------------------------------------------------------


@_make_tool
def get_quarterly_total_revenue_tool(company_name: str, fiscal_year: int, quarter: int) -> float:
    """Return total revenue (product + service) for a specific quarter.

    Args:
        company_name: Exact company name.
        fiscal_year: Year of interest (e.g. 2005).
        quarter: 1, 2, 3, or 4.
    Returns:
        Total revenue for the quarter (float, thousands USD).
    """

    return get_quarterly_total_revenue(company_name, fiscal_year, quarter)

###############################################################################
# 4️⃣  The list imported by agent_runner.py
###############################################################################

TOOLS = [
    list_companies_tool,
    list_annual_years_tool,
    get_annual_segment_breakdown_tool,
    sum_values_tool,
    compute_percent_change_tool,
    get_quarterly_total_revenue_tool,
]
