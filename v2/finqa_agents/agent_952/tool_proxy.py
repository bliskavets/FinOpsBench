from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose *smolagents*-compatible tools so that ``agent_runner.py`` can import the
symbol ``TOOLS``.

Each helper from ``tools_augmented.py`` is wrapped with the ``@tool`` decorator
(which turns an ordinary Python callable into a *smolagents* Tool object that
can be invoked by an LLM).  All docstrings follow the style expected by
``smolagents`` – every argument listed in the function signature is documented
under an ``Args:`` section so that JSON-schema generation succeeds.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_sections,
    get_categories_in_section,
    get_amount_for_category_year,
    calculate_percentage,
    list_years,
    get_metadata_value,
    get_random_category,
)

###############################################################################
# Core tools – required to solve the task
###############################################################################


@_make_tool
def list_sections_tool() -> List[str]:
    """Return the distinct financial statement *sections* available.

    Args:
    Returns:
        A list of section names, e.g. ``["Other Income & Expense", ...]``.
    """

    return list_sections()


@_make_tool
def get_categories_in_section_tool(section: str) -> List[str]:
    """Return all category names contained in a *section*.

    Args:
        section: Name of the financial statement section (case-insensitive),
            for example ``"Other Income & Expense"``.
    Returns:
        A lexicographically-sorted list of category names belonging to
        *section*.
    """

    return get_categories_in_section(section)


@_make_tool
def get_amount_for_category_year_tool(category: str, year: int) -> float:
    """Return the numeric amount for *category* in *year*.

    Args:
        category: Exact (case-insensitive) category name, e.g.
            ``"interest and dividend income"``.
        year: Four-digit fiscal year, e.g. ``2011``.

    Returns:
        Amount in USD.  If the ``(category, year)`` pair does not exist the
        function returns ``NaN`` so that the value is JSON-serialisable for the
        LLM.
    """

    result = get_amount_for_category_year(category, year)
    return float("nan") if result is None else result


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> float:
    """Compute ``(part / whole) * 100``.

    Args:
        part: Numerator of the fraction (e.g., interest income).
        whole: Denominator of the fraction (e.g., total other income).
        decimals: Number of decimal places to round the result to.  Defaults
            to ``2``.
    Returns:
        The percentage value as a float rounded to the requested number of
        decimal places.
    """

    return calculate_percentage(part, whole, decimals)

###############################################################################
# Supplementary / distraction tools – not necessary for the optimal plan
###############################################################################


@_make_tool
def list_years_tool() -> List[int]:
    """Return fiscal years present in the structured data.

    Args:
    Returns:
        A sorted list of fiscal years, e.g. ``[2008, 2009, 2010, 2011, 2012]``.
    """

    return list_years()


@_make_tool
def get_metadata_value_tool(key: str) -> Optional[str]:
    """Fetch a value from the *metadata* table (usually irrelevant).

    Args:
        key: Metadata key string.
    Returns:
        Corresponding metadata value or ``None`` if *key* is absent.
    """

    return get_metadata_value(key)


@_make_tool
def get_random_category_tool() -> str:
    """Return a random category name (for exploration / distraction).

    Args:
    Returns:
        A single category name chosen at random.
    """

    return get_random_category()

###############################################################################
# Public list of tool objects expected by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_sections_tool,
    get_categories_in_section_tool,
    get_amount_for_category_year_tool,
    calculate_percentage_tool,
    list_years_tool,
    get_metadata_value_tool,
    get_random_category_tool,
]
