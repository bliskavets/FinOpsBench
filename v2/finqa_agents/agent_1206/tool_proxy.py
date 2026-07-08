from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose domain-specific helper functions to *smolagents* so that
`agent_runner.py` can build a ``ToolCallingAgent``.  Each function is wrapped
with ``@smolagents.tools.tool`` which converts it into a Tool object whose
JSON schema is automatically derived **from the function signature *and* the
Google-style docstring below**.  Therefore *every* argument appearing in the
signature **must** be documented in an ``Args:`` section – otherwise the
schema generation will fail (see the earlier traceback).
"""

from typing import List

from smolagents.tools import tool as _make_tool  # decorator used by smolagents

# ---------------------------------------------------------------------------
# Real business logic lives in tools_augmented.py.  We simply forward calls.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_supported_companies,
    list_years_with_fx_data,
    list_fx_categories,
    get_fx_amount,
    sum_fx_amounts_by_category,
    compute_change,
)

###############################################################################
#  One thin wrapper per underlying function so the LLM can *call* it.         #
###############################################################################


@_make_tool
def list_supported_companies_tool() -> List[str]:
    """Return all company / segment names that have FX data recorded.

    Args:
        None
    Returns:
        Alphabetically-sorted list of entity names present in the database.
    """

    return list_supported_companies()


@_make_tool
def list_years_with_fx_data_tool(company: str, category: str = "direct") -> List[int]:
    """List calendar years in which *company* has FX data for *category*.

    Args:
        company: Company or segment name (case-insensitive).
        category: FX category to filter on.  Defaults to ``"direct"``.

    Returns:
        A list of integer calendar years, e.g. ``[2014, 2015]``.
    """

    return list_years_with_fx_data(company, category)


@_make_tool
def list_fx_categories_tool(company: str, year: int) -> List[str]:
    """Show which FX categories are stored for *company* in *year*.

    Args:
        company: Company or segment name.
        year: Calendar year of interest.

    Returns:
        List of category strings (e.g. ``["direct", "derivative"]``).
    """

    return list_fx_categories(company, year)


@_make_tool
def get_fx_amount_tool(company: str, year: int, category: str = "direct") -> int:
    """Return the FX gain (positive) or loss (negative) in millions.

    Args:
        company: Company or segment name.
        year: Calendar year.
        category: FX category (default ``"direct"``).

    Returns:
        Signed integer amount expressed in millions of USD.
    """

    return get_fx_amount(company, year, category)


@_make_tool
def sum_fx_amounts_by_category_tool(company: str, year: int, categories: List[str]) -> int:
    """Aggregate FX amounts across several categories for the same record.

    Args:
        company: Company or segment name.
        year: Calendar year.
        categories: List of category names whose FX amounts should be summed.

    Returns:
        Signed integer (in millions) representing the combined amount.
    """

    return sum_fx_amounts_by_category(company, year, categories)


@_make_tool
def compute_change_tool(value_from: int, value_to: int) -> int:
    """Compute the arithmetic change between two values.

    Args:
        value_from: Starting amount in millions.
        value_to:   Ending amount in millions.

    Returns:
        ``value_to − value_from`` expressed in millions.
    """

    return compute_change(value_from, value_to)


# ---------------------------------------------------------------------------
# The list imported by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_supported_companies_tool,
    list_years_with_fx_data_tool,
    list_fx_categories_tool,
    get_fx_amount_tool,
    sum_fx_amounts_by_category_tool,
    compute_change_tool,
]
