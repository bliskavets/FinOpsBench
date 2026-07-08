from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
LLM-callable *tool wrappers* around the helper functions defined in
`tools_augmented.py`.

Each wrapper is decorated with `@_make_tool` from the **smolagents** package so
that the function is converted into a `smolagents.tools.Tool` object whose
signature and docstring are automatically analysed to build a JSON schema that
an LLM can consume.  **Important:** every argument appearing in the Python
signature *must* also be documented in the docstring (otherwise smolagents
raises `DocstringParsingException`).

The public variable `TOOLS` is the list consumed by `agent_runner.py`.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_month_name,
    get_monthly_repurchase_data,
    get_quarterly_totals,
    get_withheld_shares,
    list_months_in_quarter,
    list_quarters_for_year,
    list_years_with_repurchase,
)

###############################################################################
# Primary tools – required to solve the target question
###############################################################################


@_make_tool
def list_years_with_repurchase_tool() -> List[int]:
    """Return the fiscal years that contain *any* share-repurchase records.

    Args:
        None
    Returns:
        A list of fiscal years (e.g. ``[2014, 2015]``) sorted in ascending order.
    """

    return list_years_with_repurchase()


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """List the fiscal quarters that have repurchase data for a given *year*.

    Args:
        year: The fiscal year of interest (for example ``2015``).
    Returns:
        A list of quarter numbers ``1``–``4`` (e.g. ``[2, 4]``) sorted in
        ascending order.
    """

    return list_quarters_for_year(year)


@_make_tool
def list_months_in_quarter_tool(year: int, quarter: int) -> List[int]:
    """Return the database *month_id* values for the specified (year, quarter).

    Args:
        year:    The fiscal year (e.g. ``2015``).
        quarter: Quarter number ``1``–``4``.
    Returns:
        A list of opaque integer ``month_id`` primary-key values ordered from
        the first to the last month in the quarter.
    """

    return list_months_in_quarter(year, quarter)


@_make_tool
def get_month_name_tool(month_id: int) -> str:
    """Translate an internal ``month_id`` into a human-readable month name.

    Args:
        month_id: The identifier obtained from ``list_months_in_quarter_tool``.
    Returns:
        The corresponding month name in lowercase (e.g. ``"october"``).
    """

    return get_month_name(month_id)


@_make_tool
def get_monthly_repurchase_data_tool(month_id: int) -> Dict[str, Any]:
    """Retrieve share-repurchase metrics for a single month.

    Args:
        month_id: Identifier of the month for which data are requested.
    Returns:
        A dictionary with keys:
            ``"shares"`` – Number of shares repurchased (``int``).
            ``"average_price"`` – Average price per share in USD (``float``).
    """

    return get_monthly_repurchase_data(month_id)

###############################################################################
# Supplementary / distractor tools – exposed for completeness
###############################################################################


@_make_tool
def get_withheld_shares_tool(month_id: int) -> int:
    """Return the number of tax-withheld shares for the given month.

    This tool is *not* needed to answer the target question but is provided to
    mirror the full toolset available to the agent.

    Args:
        month_id: Identifier of the month.
    Returns:
        Number of withheld shares (``int``).
    """

    return get_withheld_shares(month_id)


@_make_tool
def get_quarterly_totals_tool(year: int, quarter: int) -> Dict[str, Any]:
    """Return a pre-computed summary for the specified quarter.

    Args:
        year:    Fiscal year (e.g. ``2015``).
        quarter: Quarter number ``1``–``4``.
    Returns:
        A dictionary with keys:
            ``"total_shares"`` – Total shares repurchased in the quarter.
            ``"weighted_avg_price"`` – Weighted-average purchase price (USD).
    """

    return get_quarterly_totals(year, quarter)

###############################################################################
# Public registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_years_with_repurchase_tool,
    list_quarters_for_year_tool,
    list_months_in_quarter_tool,
    get_month_name_tool,
    get_monthly_repurchase_data_tool,
    get_withheld_shares_tool,
    get_quarterly_totals_tool,
]
