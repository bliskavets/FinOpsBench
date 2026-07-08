from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrappers around the *augmented* tool
functions.  A list called ``TOOLS`` containing all wrapped functions is
exported for import by *agent_runner.py*.

IMPORTANT:  The ``@_make_tool`` decorator used by *smolagents* parses the
function *docstrings* to auto-generate a JSON schema.  Every parameter **must**
be documented in an ``Args:`` section (Google-style) and the return value in a
``Returns:`` section; otherwise an exception is raised at import time.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_compensation_category_id,
    get_fiscal_year_id,
    fetch_expense_amount,
    list_years_for_category,
    compute_percentage,
    list_business_segments,
    get_segment_allocation_percent,
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def get_compensation_category_id_tool(name: str) -> int:
    """Return the primary-key ID of a compensation *category*.

    Args:
        name: Human-readable category label, for example ``"restricted stock"``.

    Returns:
        Integer primary-key identifier of the requested category.
    """

    return get_compensation_category_id(name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the primary-key ID of a fiscal *year*.

    Args:
        year: Four-digit calendar year (e.g. ``2005``).

    Returns:
        Primary-key identifier of the given year inside the database.
    """

    return get_fiscal_year_id(year)


@_make_tool
def fetch_expense_amount_tool(category_id: int, fiscal_year_id: int) -> float:
    """Fetch the expense amount for a *category* and *year*.

    Args:
        category_id: Primary-key ID of the compensation category.  Obtain this
            via :pyfunc:`get_compensation_category_id_tool`.
        fiscal_year_id: Primary-key ID of the fiscal year.  Obtain this via
            :pyfunc:`get_fiscal_year_id_tool`.

    Returns:
        Expense amount expressed in **thousands of US dollars**.
    """

    return fetch_expense_amount(category_id, fiscal_year_id)


@_make_tool
def list_years_for_category_tool(category_id: int) -> List[int]:
    """List all fiscal years that contain data for the specified *category*.

    Args:
        category_id: Primary-key ID of the compensation category.

    Returns:
        Chronologically-sorted list of fiscal years, e.g. ``[2004, 2005, 2006]``.
    """

    return list_years_for_category(category_id)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute and format ``(part / whole) × 100``.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        decimals: Number of decimal places to include in the formatted result.
            Defaults to ``1``.

    Returns:
        Percentage string with a trailing percent sign, e.g. ``"39.5%"``.
    """

    return compute_percentage(part, whole, decimals)

###############################################################################
# Distractor tools – included for completeness                                #
###############################################################################


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of all business segments (noise helper).

    Args:
    Returns:
        List of business-segment names present in the database.
    """

    return list_business_segments()


@_make_tool
def get_segment_allocation_percent_tool(expense_fact_id: int, segment_name: str) -> float:
    """Return the allocation percentage of an expense to a business segment.

    Args:
        expense_fact_id: Primary-key ID from the ``expense_fact`` table.
        segment_name: Name of the business segment whose allocation you want.

    Returns:
        Allocation percentage expressed as a decimal fraction (e.g. ``0.25``
        for 25 %).
    """

    return get_segment_allocation_percent(expense_fact_id, segment_name)

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    get_compensation_category_id_tool,
    get_fiscal_year_id_tool,
    fetch_expense_amount_tool,
    list_years_for_category_tool,
    compute_percentage_tool,
    # Distractors -----------------------------------------------------------
    list_business_segments_tool,
    get_segment_allocation_percent_tool,
]