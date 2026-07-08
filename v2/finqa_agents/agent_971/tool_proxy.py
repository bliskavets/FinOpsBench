from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the exact same utilities defined in *tools_augmented.py* but wrapped
with the `@smolagents.tools.tool` decorator so that HuggingFace’s *smolagents*
agent can discover and call them.  The decorated tool objects are exported as
`TOOLS`, which is what *agent_runner.py* expects to import.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    find_categories_containing,
    list_all_categories,
    list_categories_for_year,
    get_category_grouping,
    get_financing_amount,
    get_quarterly_financing_amount,
    get_macro_indicator,
    compute_ratio,
)

###############################################################################
# Wrapper functions – converted into *smolagents* tools                       #
###############################################################################


@_make_tool
def find_categories_containing_tool(keyword: str) -> List[str]:
    """Return financing category names that contain *keyword*.

    Args:
        keyword: Sub-string to search for (case-insensitive).

    Returns:
        A list of category names whose text contains *keyword*.
    """

    return find_categories_containing(keyword)


@_make_tool
def list_all_categories_tool() -> List[str]:
    """List **all** financing category names stored in the database.

    Args:
        None

    Returns:
        Alphabetically sorted list of every category name present in the DB.
    """

    return list_all_categories()


@_make_tool
def list_categories_for_year_tool(year: int) -> List[str]:
    """Return categories that have *annual* records for *year*.

    Args:
        year: Calendar year for which to retrieve category names (e.g., 2008).

    Returns:
        Category names that possess an annual financing record for *year*.
    """

    return list_categories_for_year(year)


@_make_tool
def get_category_grouping_tool(category_name: str) -> str:
    """Return the high-level grouping label for *category_name*.

    Args:
        category_name: Exact category name (e.g., "securities borrowed").

    Returns:
        The grouping string (e.g., "collateralized_financing").
    """

    return get_category_grouping(category_name)


@_make_tool
def get_financing_amount_tool(year: int, category_name: str) -> float:
    """Fetch the *annual* financing amount for the given inputs.

    Args:
        year: Calendar year (e.g., 2008).
        category_name: Exact category name (must exist in DB).

    Returns:
        Amount in USD *millions* for the specified category and year.
    """

    return get_financing_amount(year, category_name)


@_make_tool
def get_quarterly_financing_amount_tool(year: int, quarter: str, category_name: str) -> float:
    """Return the *quarterly* financing amount (mostly a distractor).

    Args:
        year: Calendar year (e.g., 2008).
        quarter: One of "Q1", "Q2", "Q3", "Q4".
        category_name: Exact category name.

    Returns:
        Quarterly amount in USD *millions*.
    """

    return get_quarterly_financing_amount(year, quarter, category_name)


@_make_tool
def get_macro_indicator_tool(year: int, indicator_name: str) -> float:
    """Retrieve a macro-economic indicator value (distractor).

    Args:
        year: Calendar year (e.g., 2008).
        indicator_name: Indicator description (e.g., "GDP growth %").

    Returns:
        The requested indicator value as a float.
    """

    return get_macro_indicator(year, indicator_name)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimal_places: int = 1) -> float:
    """Compute *numerator ÷ denominator* and round.

    Args:
        numerator: Dividend.
        denominator: Divisor.
        decimal_places: Number of digits to keep after the decimal point.

    Returns:
        The rounded ratio as a float.
    """

    return compute_ratio(numerator, denominator, decimal_places)

###############################################################################
# Public registry required by *agent_runner.py*                               #
###############################################################################

TOOLS = [
    find_categories_containing_tool,
    list_all_categories_tool,
    list_categories_for_year_tool,
    get_category_grouping_tool,
    get_financing_amount_tool,
    get_quarterly_financing_amount_tool,
    get_macro_indicator_tool,
    compute_ratio_tool,
]
