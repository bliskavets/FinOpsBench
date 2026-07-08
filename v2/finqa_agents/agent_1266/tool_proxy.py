from __future__ import annotations

"""tool_proxy.py – exposes the public helpers from *tools_augmented.py* as
smolagents-compatible tools.  Each wrapper supplies a fully-specified
Google-style docstring so that **smolagents** can successfully generate the
JSON schema it needs for function calling.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw domain-logic helpers (imported from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_obligation_categories,
    get_obligation_amount,
    is_category_included_in_total,
    get_reported_total_commitments,
    sum_included_obligations,
    calculate_percentage,
    get_random_misc_obligation,
)

###############################################################################
# Wrapped versions – every docstring contains an Args/Returns section that
# smolagents can parse when building the JSON schema.
###############################################################################


@_make_tool
def list_available_years_tool() -> List[str]:
    """Return every calendar-year label present in the obligations database.

    Returns:
        list[str]: Year labels such as "2016", "2019", "thereafter", etc.
    """

    return list_available_years()


@_make_tool
def list_obligation_categories_tool(included_only: Optional[bool] = None) -> List[str]:
    """Return obligation-category names, optionally filtered by inclusion flag.

    Args:
        included_only: Filter behaviour.
            • True  – return only categories that are *included* in the company-reported totals.
            • False – return only categories that are *excluded* from the totals.
            • None  – return **all** categories regardless of inclusion status.

    Returns:
        list[str]: The obligation-category names matching the filter.
    """

    return list_obligation_categories(included_only)


@_make_tool
def get_obligation_amount_tool(year: str, category: str) -> float:
    """Return the amount (in millions) for *category* in *year*.

    Args:
        year: Calendar-year label (e.g., "2016").
        category: Obligation category name (e.g., "lease").

    Returns:
        float: Dollar amount in millions.
    """

    return get_obligation_amount(year, category)


@_make_tool
def is_category_included_in_total_tool(category: str) -> bool:
    """Check whether *category* is counted in the company-reported totals.

    Args:
        category: Obligation category to test (e.g., "lease").

    Returns:
        bool: True if the category is included, False otherwise.
    """

    return is_category_included_in_total(category)


@_make_tool
def get_reported_total_commitments_tool(year: str) -> float:
    """Return the company-reported *total future minimum commitments* for *year*.

    Args:
        year: Calendar-year label (e.g., "2016").

    Returns:
        float: Total future commitments in millions.
    """

    return get_reported_total_commitments(year)


@_make_tool
def sum_included_obligations_tool(year: str) -> float:
    """Dynamically sum all obligation categories that feed into the published total.

    Args:
        year: Calendar-year label (e.g., "2016").

    Returns:
        float: Sum of included obligations (millions).
    """

    return sum_included_obligations(year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 0) -> str:
    """Compute what percentage *part* represents of *whole* and format the result.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        precision: Number of decimal places to round to (default **0**, which
            yields the nearest whole percent).

    Returns:
        str: Percentage value suffixed with the "%" symbol (e.g., "12%" or "12.3%").
    """

    return calculate_percentage(part, whole, precision)


@_make_tool
def get_random_misc_obligation_tool(year: str) -> float:
    """Return the amount of the *irrelevant* "misc" obligation category for *year*.

    Args:
        year: Calendar-year label.

    Returns:
        float: Miscellaneous obligation amount in millions.
    """

    return get_random_misc_obligation(year)


# ---------------------------------------------------------------------------
# Exported list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    list_obligation_categories_tool,
    get_obligation_amount_tool,
    is_category_included_in_total_tool,
    get_reported_total_commitments_tool,
    sum_included_obligations_tool,
    calculate_percentage_tool,
    get_random_misc_obligation_tool,
]