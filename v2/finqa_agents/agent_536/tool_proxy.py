from __future__ import annotations
"""tool_proxy.py
Expose every helper function from tools_augmented.py as a *smolagents* tool.
Each wrapper provides a Google-style docstring that fully describes every
parameter and the return value so that *smolagents* can auto-derive a JSON
schema.  The wrapped callables are gathered in the public ``TOOLS`` list which
is imported by agent_runner.py.
"""

from typing import List, Dict, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw domain helpers (NOT decorated)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    get_amount_for_category,
    compute_percentage_change,
    get_all_movements_for_year,
    get_year_commentary,
    compute_absolute_change,
)

# ---------------------------------------------------------------------------
# Wrapped helpers – the LLM can call **only** these
# ---------------------------------------------------------------------------


@_make_tool
def list_categories_tool() -> List[str]:  # noqa: D401
    """Return every textual label used for roll-forward line items.

    Returns:
        List[str]: All category descriptions such as "balance at december 31",
        "additions for current year tax positions", etc.
    """

    return list_categories()


@_make_tool
def get_amount_for_category_tool(year: int, category_description: str) -> int:  # noqa: D401
    """Retrieve the dollar amount (in millions) booked for *category* in *year*.

    Args:
        year: Fiscal year of interest (e.g., 2018).
        category_description: Exact wording of the category as returned by
            ``list_categories_tool`` (for example, "balance at december 31").

    Returns:
        int: Amount in millions of USD recorded for the specified line item.
    """

    return get_amount_for_category(year, category_description)


@_make_tool
def compute_percentage_change_tool(start_value: Union[int, float], end_value: Union[int, float]) -> str:  # noqa: D401
    """Calculate the percentage change from *start_value* to *end_value*.

    Args:
        start_value: The beginning value of the series (denominator).
        end_value:   The ending value of the series (numerator).

    Returns:
        str: Percentage change rounded to the nearest whole percent, expressed
        as a string with a trailing percent sign (e.g., "33%").
    """

    return compute_percentage_change(start_value, end_value)


@_make_tool
def get_all_movements_for_year_tool(year: int) -> Dict[str, int]:  # noqa: D401
    """Return a mapping of every movement / balance category recorded in *year*.

    Args:
        year: Fiscal year for which the full roll-forward should be fetched.

    Returns:
        Dict[str, int]: Mapping ``{category_description: amount}`` containing
        one entry for each category present in the database for the given year.
    """

    return get_all_movements_for_year(year)


@_make_tool
def get_year_commentary_tool(year: int) -> str:  # noqa: D401
    """Fetch narrative commentary attached to a particular fiscal year.

    Args:
        year: Fiscal year of interest.

    Returns:
        str: Descriptive commentary text (may be an empty string if none is
        stored).  This information is largely contextual noise for the task at
        hand.
    """

    return get_year_commentary(year)


@_make_tool
def compute_absolute_change_tool(start_value: Union[int, float], end_value: Union[int, float]) -> int:  # noqa: D401
    """Return the simple arithmetic difference ``end_value − start_value``.

    Args:
        start_value: Initial value.
        end_value:   Final value.

    Returns:
        int: The absolute change in the same units as the inputs (millions of
        USD if the inputs are millions).
    """

    return compute_absolute_change(start_value, end_value)


# ---------------------------------------------------------------------------
# Public: list of tools to be imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_categories_tool,
    get_amount_for_category_tool,
    compute_percentage_change_tool,
    get_all_movements_for_year_tool,
    get_year_commentary_tool,
    compute_absolute_change_tool,
]