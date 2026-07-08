from __future__ import annotations

"""tool_proxy.py
Thin wrapper around the helper functions defined in *tools_augmented.py* so
that they can be consumed by *smolagents* via JSON-based function calling.

Each public function from *tools_augmented.py* is re-exported here through a
small wrapper that (1) adds an easy-to-understand docstring with explicit
argument / return-value sections, and (2) is decorated with
``@smolagents.tools.tool`` so that the library can automatically derive the
JSON schema that the OpenAI tool-calling models expect.

The list ``TOOLS`` collected at the bottom is what *agent_runner.py* imports
and feeds into the ``ToolCallingAgent`` constructor.
"""

from typing import List, Optional, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *real* business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_liability_categories,
    get_category_id_by_name,
    get_liability_amount,
    get_precalculated_total_liabilities,
    get_all_liability_amounts_for_year,
    # Distraction / noise helpers – still exposed so the catalogue matches
    get_quarterly_liability_amount,
    get_total_quarterly_environmental_liabilities,
)

###############################################################################
# Core, helpful tools
###############################################################################

@_make_tool
def list_liability_categories_tool() -> List[str]:
    """Return every liability-category name present in the database.

    Returns:
        List[str]: Alphabetically-sorted list of category names.
    """

    return list_liability_categories()


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> Optional[int]:
    """Translate a *category_name* to its internal ``category_id`` surrogate key.

    Args:
        category_name (str): Human-readable liability category name (case-insensitive).

    Returns:
        Optional[int]: Unique integer *category_id* if found, otherwise ``None``.
    """

    return get_category_id_by_name(category_name)


@_make_tool
def get_liability_amount_tool(year: int, category_id: int) -> Optional[float]:
    """Fetch the dollar amount for a particular (year, category) pair.

    Args:
        year (int): Fiscal year of interest (e.g., 2017).
        category_id (int): Surrogate key obtained via ``get_category_id_by_name_tool``.

    Returns:
        Optional[float]: Amount in *millions* of USD, or ``None`` if not found.
    """

    return get_liability_amount(year, category_id)


@_make_tool
def get_precalculated_total_liabilities_tool(year: int) -> Optional[float]:
    """Return the company-reported *total regulatory liabilities* for the given year.

    Args:
        year (int): Fiscal year (e.g., 2017).

    Returns:
        Optional[float]: Total regulatory liabilities (millions USD) if available; ``None`` otherwise.
    """

    return get_precalculated_total_liabilities(year)


@_make_tool
def get_all_liability_amounts_for_year_tool(year: int) -> Dict[str, float]:
    """Return a mapping of **all** liability amounts for the specified year.

    Args:
        year (int): Fiscal year (e.g., 2017).

    Returns:
        Dict[str, float]: Mapping ``{category_name: amount}`` (amount in millions USD).
    """

    return get_all_liability_amounts_for_year(year)

###############################################################################
# Distraction / supplementary tools
###############################################################################

@_make_tool
def get_quarterly_liability_amount_tool(year: int, quarter: str, category_name: str) -> Optional[float]:
    """Quarter-level liability amount for a given category.

    Args:
        year (int): Fiscal year (e.g., 2017).
        quarter (str): One of "Q1", "Q2", "Q3", "Q4" (case-insensitive).
        category_name (str): Human-readable liability category name.

    Returns:
        Optional[float]: Amount for that specific quarter (millions USD) or ``None`` if absent.
    """

    return get_quarterly_liability_amount(year, quarter, category_name)


@_make_tool
def get_total_quarterly_environmental_liabilities_tool(year: int) -> float:
    """Sum of environmental-remediation liabilities across all quarters of a year.

    Args:
        year (int): Fiscal year (e.g., 2017).

    Returns:
        float: Aggregate quarterly environmental-remediation liabilities (millions USD). Returns 0.0 if no data.
    """

    return get_total_quarterly_environmental_liabilities(year)

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_liability_categories_tool,
    get_category_id_by_name_tool,
    get_liability_amount_tool,
    get_precalculated_total_liabilities_tool,
    get_all_liability_amounts_for_year_tool,
    # Distraction tools at the end
    get_quarterly_liability_amount_tool,
    get_total_quarterly_environmental_liabilities_tool,
]
