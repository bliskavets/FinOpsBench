from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the domain-specific helpers found in *tools_augmented.py*
as *smolagents* Tool objects so that **agent_runner.py** can import and use
them via the global ``TOOLS`` list.

Every public function is wrapped with the ``@tool`` decorator supplied by the
*smolagents* package.  The decorator inspects the docstring to build a JSON
schema; therefore each argument and return value is documented explicitly.
"""

from typing import List, Optional, Tuple

from tools_augmented import (
    search_factors_by_keywords,
    get_factor_description,
    get_fiscal_years_with_factors,
    get_after_tax_earnings,
    get_previous_fiscal_year,
    calculate_percentage_change,
    get_quarterly_net_sales,
    get_other_metric,
    list_metrics_for_year,
    list_all_factors,
)

from smolagents.tools import tool as _make_tool

###############################################################################
#                               Core wrappers                                #
###############################################################################


@_make_tool
def search_factors_by_keywords_tool(keywords: List[str]) -> List[int]:
    """Return *factor_id* values whose description contains **all** keywords.

    Args:
        keywords: A list of keywords that each must appear (case-insensitive)
            within the factor description.

    Returns:
        A list of integer ``factor_id`` values satisfying the search criteria.
        The list is empty when no match is found.
    """

    return search_factors_by_keywords(keywords)


@_make_tool
def get_factor_description_tool(factor_id: int) -> Optional[str]:
    """Fetch the narrative description for a single *factor_id*.

    Args:
        factor_id: Identifier of the factor for which the description is
            requested.

    Returns:
        The description string if the id exists, otherwise ``None``.
    """

    return get_factor_description(factor_id)


@_make_tool
def get_fiscal_years_with_factors_tool(factor_ids: List[int], match_all: bool = True) -> List[int]:
    """Retrieve fiscal years linked with the supplied factor(s).

    Args:
        factor_ids: One or more factor identifiers.
        match_all: When ``True`` (default) only years associated with **all**
            identifiers are returned (set intersection).  When ``False`` the
            function returns years linked with *any* id (set union).

    Returns:
        A sorted list of fiscal years.
    """

    years = get_fiscal_years_with_factors(factor_ids, match_all)
    return sorted(years)


@_make_tool
def get_after_tax_earnings_tool(fiscal_year: int) -> Optional[float]:
    """Return after-tax earnings from joint ventures for *fiscal_year*.

    Args:
        fiscal_year: Year for which the earnings figure is requested.

    Returns:
        Earnings in millions of USD or ``None`` when unavailable.
    """

    return get_after_tax_earnings(fiscal_year)


@_make_tool
def get_previous_fiscal_year_tool(fiscal_year: int) -> Optional[int]:
    """Return the year immediately preceding *fiscal_year* if present.

    Args:
        fiscal_year: Reference year (e.g., 2014).

    Returns:
        The preceding fiscal year (e.g., 2013) or ``None`` when absent.
    """

    return get_previous_fiscal_year(fiscal_year)


@_make_tool
def calculate_percentage_change_tool(current_value: float, previous_value: float) -> float:
    """Compute percentage change from *previous_value* to *current_value*.

    Args:
        current_value: The later value in the series.
        previous_value: The earlier/base value in the series.

    Returns:
        Percentage change expressed as ``(current - previous) / previous * 100``.
        Negative values denote a reduction.
    """

    return calculate_percentage_change(current_value, previous_value)

###############################################################################
#                           Supplementary wrappers                           #
###############################################################################


@_make_tool
def get_quarterly_net_sales_tool(fiscal_year: int, quarter: int) -> Optional[float]:
    """Return net sales (USD millions) for a given quarter.

    Args:
        fiscal_year: Fiscal year (e.g., 2015).
        quarter: Quarter number in the range 1-4.

    Returns:
        Net sales in millions or ``None`` if no data is recorded.
    """

    return get_quarterly_net_sales(fiscal_year, quarter)


@_make_tool
def get_other_metric_tool(fiscal_year: int, metric_name: str) -> Optional[float]:
    """Retrieve a miscellaneous financial metric for *fiscal_year*.

    Args:
        fiscal_year: Fiscal year of interest.
        metric_name: Name of the metric, e.g., ``"sg&a_expense_million"``.

    Returns:
        Metric value as a float or ``None`` when unavailable.
    """

    return get_other_metric(fiscal_year, metric_name)


@_make_tool
def list_metrics_for_year_tool(fiscal_year: int) -> List[str]:
    """List all metric names stored for *fiscal_year*.

    Args:
        fiscal_year: The fiscal year whose metrics are listed.

    Returns:
        A list of metric name strings.
    """

    return list_metrics_for_year(fiscal_year)


@_make_tool
def list_all_factors_tool() -> List[Tuple[int, str]]:
    """Return the entire catalogue of factors.

    Args:
        None

    Returns:
        A list of ``(factor_id, description)`` tuples.
    """

    return list_all_factors()

###############################################################################
#                                 Registry                                   #
###############################################################################

TOOLS = [
    # Core tools
    search_factors_by_keywords_tool,
    get_factor_description_tool,
    get_fiscal_years_with_factors_tool,
    get_after_tax_earnings_tool,
    get_previous_fiscal_year_tool,
    calculate_percentage_change_tool,
    # Supplementary / distraction tools
    get_quarterly_net_sales_tool,
    get_other_metric_tool,
    list_metrics_for_year_tool,
    list_all_factors_tool,
]