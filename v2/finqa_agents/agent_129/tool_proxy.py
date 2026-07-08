from __future__ import annotations

"""tool_proxy.py – wraps the helpers from *tools_augmented.py* with
HuggingFace **smolagents** `@tool` decorator so that they can be executed by a
`ToolCallingAgent`.

Every exported tool contains a full Google-style docstring with *Args* and
*Returns* sections – this is **required** by *smolagents* which parses the
function’s docstring to build the JSON-schema passed to the model.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_period_ids_for_fiscal_quarter,
    get_shares_sold,
    get_average_price,
    # ---- distractors ----
    get_period_date_range,
    list_all_fiscal_years,
)

###############################################################################
# Core tools – necessary to compute the cash-flow impact                      #
###############################################################################


@_make_tool
def list_period_ids_for_fiscal_quarter_tool(year: int, quarter: int) -> List[int]:
    """Return all *period_id* values that belong to a fiscal quarter.

    Args:
        year: Fiscal year, e.g. ``2013``.
        quarter: Fiscal quarter number in the range 1-4.

    Returns:
        A list of internal period identifiers ordered chronologically.
    """

    return list_period_ids_for_fiscal_quarter(year, quarter)


@_make_tool
def get_shares_sold_tool(period_id: int) -> int:
    """Return the quantity of Snap-on common shares sold in a period.

    Args:
        period_id: Internal identifier of the reporting period obtained from
            :pyfunc:`list_period_ids_for_fiscal_quarter_tool`.

    Returns:
        The number of shares sold during the specified period.
    """

    return get_shares_sold(period_id)


@_make_tool
def get_average_price_tool(period_id: int) -> float:
    """Return the weighted-average selling price per share for a period.

    Args:
        period_id: Internal identifier of the reporting period.

    Returns:
        The average selling price per share (USD) achieved in that period.
    """

    return get_average_price(period_id)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution  #
###############################################################################


@_make_tool
def get_period_date_range_tool(period_id: int) -> Tuple[str, str]:
    """Return the calendar date range for a period.

    Args:
        period_id: Internal identifier of the period.

    Returns:
        A tuple ``(start_date, end_date)`` where each element is an ISO date
        string in the form ``YYYY-MM-DD``.
    """

    return get_period_date_range(period_id)


@_make_tool
def list_all_fiscal_years_tool() -> List[int]:
    """Return every distinct fiscal year present in the dataset.

    Returns:
        A list of fiscal-year integers sorted in ascending order.
    """

    return list_all_fiscal_years()

###############################################################################
# Public export – imported by *agent_runner.py*                               #
###############################################################################

TOOLS = [
    list_period_ids_for_fiscal_quarter_tool,
    get_shares_sold_tool,
    get_average_price_tool,
    # distractors
    get_period_date_range_tool,
    list_all_fiscal_years_tool,
]
