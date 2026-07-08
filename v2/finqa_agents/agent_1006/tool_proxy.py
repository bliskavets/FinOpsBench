from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------
A light-weight bridge that exposes the high-level helpers implemented in
*tools_augmented.py* as *smolagents*-compatible tools.  The wrappers are
kept intentionally thin – they merely forward the call to the underlying
function while providing a rich docstring so that *smolagents* can build
accurate JSON schemas for tool invocation.

The list called `TOOLS` – imported by *agent_runner.py* – contains the
wrapped tool objects in the exact order expected by the reference agent
logic (see `agent.py`).
-------------------------------------------------------------------"""

from pathlib import Path
from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic DB exists before any tool is called
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database  # noqa: E402

build_database(Path("synthetic_finance.db"))

# ---------------------------------------------------------------------------
# Underlying domain helpers – will be wrapped into tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_category_id_by_alias,
    get_category_name,
    get_fy_cash_flow,
    magnitude,
    ratio,
    list_income_statement_categories,
    get_quarterly_cash_flows,
)

# ---------------------------------------------------------------------------
# Tool wrappers
# ---------------------------------------------------------------------------

@_make_tool
def find_category_id_by_alias_tool(alias: str) -> int:
    """Translate a human-readable alias (e.g. "investing activities") to the
    internal *category_id* used by the finance database.

    Args:
        alias: Business-friendly category label.
    Returns:
        Integer identifier corresponding to the supplied alias.
    """
    return find_category_id_by_alias(alias)


@_make_tool
def get_category_name_tool(category_id: int) -> str:
    """Return the canonical category name for the given internal identifier.

    Args:
        category_id: Numeric id as returned by
            `find_category_id_by_alias_tool`.
    Returns:
        Canonical (database) category name.
    """
    return get_category_name(category_id)


@_make_tool
def get_fy_cash_flow_tool(year: int, category_id: int) -> float:
    """Fetch the *signed* full-year cash-flow amount for a category and year.

    Args:
        year: Fiscal year (e.g. 2005).
        category_id: Internal identifier for the cash-flow category.
    Returns:
        Signed cash-flow figure (millions of USD).  Out-flows are negative.
    """
    return get_fy_cash_flow(year, category_id)


@_make_tool
def magnitude_tool(value: float) -> float:
    """Return the absolute (positive) magnitude of *value*.

    Args:
        value: Signed numeric value.
    Returns:
        Absolute value of *value*.
    """
    return magnitude(value)


@_make_tool
def ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute `numerator / denominator` rounded to *decimals* decimal places.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio.
        decimals: Number of decimal places (default 2).
    Returns:
        Rounded ratio as a float.
    """
    return ratio(numerator, denominator, decimals)


# ------------------------- supplementary / distraction ----------------------

@_make_tool
def list_income_statement_categories_tool() -> List[str]:
    """Return the list of category names belonging to the income-statement group.
    Primarily a distraction for the target task but exposed to widen the tool
    search space.

    Returns:
        List of income-statement category names.
    """
    return list_income_statement_categories()


@_make_tool
def get_quarterly_cash_flows_tool(year: int, alias: str) -> List[float]:
    """Return the four quarterly cash-flow figures for the specified alias.

    Args:
        year: Fiscal year (e.g. 2005).
        alias: Human-readable category alias (e.g. "investing activities").
    Returns:
        List of 4 floats corresponding to Q1 – Q4.
    """
    return get_quarterly_cash_flows(year, alias)


# ---------------------------------------------------------------------------
# Aggregate into the list expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    find_category_id_by_alias_tool,
    get_category_name_tool,
    get_fy_cash_flow_tool,
    magnitude_tool,
    ratio_tool,
    list_income_statement_categories_tool,
    get_quarterly_cash_flows_tool,
]
