from __future__ import annotations

"""tool_proxy.py – Expose the helpers from ``tools_augmented.py`` as
smolagents-compatible *tools*.

The agent_runner.py script imports a single symbol – ``TOOLS`` – which must be
a list of **decorated** callables (created with ``smolagents.tools.tool``).
Each wrapper below merely forwards the call to the underlying helper but
contains a *fully-specified* Google-style docstring so that **smolagents** can
successfully derive an OpenAI-function JSON schema for every argument and
return value.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    search_category,
    get_accrual_amount,
    calculate_percentage_change,
    get_adjustment_sum,
)

###############################################################################
#                           Tool wrappers                                     #
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the synthetic database.

    Returns:
        List[int]: Unordered list of fiscal-year integers, e.g. ``[2014, 2015]``.
    """

    return list_fiscal_years()


@_make_tool
def search_category_tool(keyword: str) -> List[str]:
    """Find category codes whose *code* **or** *label* contains ``keyword``.

    Args:
        keyword (str): Case-insensitive substring to match – e.g. "interest".

    Returns:
        List[str]: Category *codes* matching the search criteria.
    """

    return search_category(keyword)


@_make_tool
def get_accrual_amount_tool(year: int, category_code: str) -> float:
    """Retrieve the accrual amount for the given fiscal year & category.

    Args:
        year (int): Fiscal year of interest – e.g. ``2016``.
        category_code (str): Canonical category code such as
            ``"interest_and_penalties"``.

    Returns:
        float: Accrual amount (millions of USD) stored in the database.
    """

    return get_accrual_amount(year, category_code)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, decimals: int = 2) -> float:
    """Compute the *truncated* percentage change between two numbers.

    Args:
        new_value (float): The more recent number – numerator of the change.
        old_value (float): The prior-period number – denominator of the change.
        decimals (int, optional): Decimal precision to *keep* (defaults to 2).

    Returns:
        float: Percentage change, truncated toward zero to ``decimals`` places.
    """

    return calculate_percentage_change(new_value, old_value, decimals)


@_make_tool
def get_adjustment_sum_tool(year: int, category_code: str) -> float:
    """Return the *sum* of adjustment entries for the specified inputs.

    This helper is a **distractor** – it is *not required* for the target
    analytic task but enlarges the tool surface area.

    Args:
        year (int): Fiscal year whose adjustments should be aggregated.
        category_code (str): Category whose adjustments are queried.

    Returns:
        float: Net adjustment amount (could be negative) in millions of USD.
    """

    return get_adjustment_sum(year, category_code)


# ---------------------------------------------------------------------------
# Public TOOLS list – imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_fiscal_years_tool,
    search_category_tool,
    get_accrual_amount_tool,
    calculate_percentage_change_tool,
    get_adjustment_sum_tool,  # distractor
]
