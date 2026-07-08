from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose *smolagents*-compatible tool wrappers around the helper functions that
live in ``tools_augmented.py``.  Every wrapper is decorated with
``@_make_tool`` so that ``smolagents`` can auto-discover the JSON schema from
the function signature **and** its docstring.  Therefore *all* multi-argument
wrappers include explicit ``Args`` / ``Returns`` sections so the schema
creation does not raise ``DocstringParsingException``.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level business-logic helpers (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_debt_categories as _list_debt_categories,
    get_period_metadata as _get_period_metadata,
    get_periods_for_year_range as _get_periods_for_year_range,
    get_special_period_label_after_year as _get_special_period_label_after_year,
    fetch_debt_amount as _fetch_debt_amount,
    sum_numbers as _sum_numbers,
    add as _add,
    subtract as _subtract,
)

# ---------------------------------------------------------------------------
# Smolagents-ready wrappers – the actual *tools* seen by the LLM agent
# ---------------------------------------------------------------------------

@_make_tool
def list_debt_categories_tool() -> List[str]:
    """Return the names of every debt category stored in the database.

    Examples include "property mortgages", "joint venture debt", etc.

    Args:
    Returns:
        A list of debt-category names in alphabetical order.
    """

    return _list_debt_categories()


@_make_tool
def get_period_metadata_tool(label: str) -> Dict[str, Any]:
    """Return metadata for a given *period* label.

    Args:
        label: The period label whose metadata you want (e.g. "2014", "thereafter").
    Returns:
        A dict with the following keys:
            • label – the original label (str)
            • start_year – first year covered by the period (int | None)
            • end_year – last year covered or *None* if open-ended (int | None)
            • is_aggregate – whether the period is an aggregate such as "total" (bool)
    """

    return _get_period_metadata(label)


@_make_tool
def get_periods_for_year_range_tool(start_year: int, end_year: int) -> List[str]:
    """List every non-aggregate period whose *start_year* falls inside a range.

    Args:
        start_year: First year of the inclusive range (e.g. 2012).
        end_year:   Last year of the inclusive range (e.g. 2016).
    Returns:
        A list of period labels sorted by *start_year* ascending.
    """

    return _get_periods_for_year_range(start_year, end_year)


@_make_tool
def get_special_period_label_after_year_tool(year: int) -> str:
    """Return the open-ended period label that begins one year after *year*.

    Args:
        year: A reference year (e.g. 2016).  The function finds the period that
              starts in ``year + 1`` and has no ``end_year`` (NULL).
    Returns:
        The period label, typically "thereafter" for the current dataset.
    """

    return _get_special_period_label_after_year(year)


@_make_tool
def fetch_debt_amount_tool(debt_category: str, period_label: str) -> int:
    """Return the dollar amount for *debt_category* during *period_label*.

    Args:
        debt_category: The debt-category name, exactly as stored in the DB.
        period_label:  The period label (e.g. "2015", "thereafter").
    Returns:
        The amount in **dollars** (int).
    """

    return _fetch_debt_amount(debt_category, period_label)


@_make_tool
def sum_numbers_tool(nums: List[int]) -> int:
    """Return the arithmetic sum of the integers in *nums*.

    Args:
        nums: A list of integers to be added together.
    Returns:
        The sum of the list elements.
    """

    return _sum_numbers(nums)


@_make_tool
def add_tool(a: int, b: int) -> int:
    """Return *a* + *b* – supplied for agents that build sums iteratively.

    Args:
        a: First addend.
        b: Second addend.
    Returns:
        The sum ``a + b``.
    """

    return _add(a, b)


@_make_tool
def subtract_tool(minuend: int, subtrahend: int) -> int:
    """Return *minuend* − *subtrahend*.

    Args:
        minuend:     The value to subtract *from*.
        subtrahend:  The value that will be subtracted.
    Returns:
        The difference ``minuend - subtrahend``.
    """

    return _subtract(minuend, subtrahend)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_debt_categories_tool,
    get_period_metadata_tool,
    get_periods_for_year_range_tool,
    get_special_period_label_after_year_tool,
    fetch_debt_amount_tool,
    sum_numbers_tool,
    add_tool,
    subtract_tool,
]
