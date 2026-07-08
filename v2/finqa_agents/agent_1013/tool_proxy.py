from __future__ import annotations

"""tool_proxy.py
This module exposes the underlying domain-specific helper functions defined in
*tools_augmented.py* as *smolagents* compatible tools.  The list named **TOOLS**
contains every tool that the benchmark agent is expected to call from
agent_runner.py.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_share_classes,
    list_quarter_descriptions,
    get_quarter_price_high,
    get_quarter_price_low,
    compute_percentage_change,
    # optional / distraction helpers
    get_yearly_peak_price,
    get_noise_metric,
)

###############################################################################
#                             Tool wrappers                                   #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all company names stored in the
    synthetic finance database.

    Returns:
        List[str]: Every distinct company name.
    """
    return list_companies()


@_make_tool
def list_share_classes_tool(company_name: str) -> List[str]:
    """List all share-class symbols for *company_name*.

    Args:
        company_name (str): Exact company name as returned by
            *list_companies_tool*.

    Returns:
        List[str]: Symbols such as ["A", "B", "C"].
    """
    return list_share_classes(company_name)


@_make_tool
def list_quarter_descriptions_tool(company_name: str, year: int) -> List[str]:
    """Return textual descriptions for each quarter of *year*.

    Args:
        company_name (str): Company of interest.
        year (int): Fiscal year (e.g. 2004).

    Returns:
        List[str]: Descriptions like "quarter ended June 30".
    """
    return list_quarter_descriptions(company_name, year)


@_make_tool
def get_quarter_price_high_tool(
    company_name: str,
    share_class_symbol: str,
    year: int,
    quarter_description: str,
) -> float:
    """Retrieve the recorded *high* price for the specified quarter.

    Args:
        company_name (str): Company name.
        share_class_symbol (str): Share-class symbol (e.g. "A").
        year (int): Fiscal year (e.g. 2004).
        quarter_description (str): Exact description string as returned by
            *list_quarter_descriptions_tool*.

    Returns:
        float: High price for the quarter.
    """
    return get_quarter_price_high(company_name, share_class_symbol, year, quarter_description)


@_make_tool
def get_quarter_price_low_tool(
    company_name: str,
    share_class_symbol: str,
    year: int,
    quarter_description: str,
) -> float:
    """Retrieve the recorded *low* price for the specified quarter (mirror of
    the *high*-price tool).

    Args:
        company_name (str): Company name.
        share_class_symbol (str): Share-class symbol.
        year (int): Fiscal year.
        quarter_description (str): Quarter description string.

    Returns:
        float: Low price for the quarter.
    """
    return get_quarter_price_low(company_name, share_class_symbol, year, quarter_description)


@_make_tool
def compute_percentage_change_tool(from_value: float, to_value: float, decimal_places: int = 1) -> float:
    """Compute the percentage change from *from_value* → *to_value*.

    Args:
        from_value (float): Starting value (denominator).
        to_value (float): Ending value (numerator).
        decimal_places (int, optional): Number of decimals to round to. Default
            is **1**.

    Returns:
        float: Percentage difference rounded to *decimal_places* places.
    """
    return compute_percentage_change(from_value, to_value, decimal_places)

###############################################################################
# Distraction / auxiliary tools – truthful but not needed for the benchmark   #
###############################################################################


@_make_tool
def get_yearly_peak_price_tool(company_name: str, share_class_symbol: str, year: int) -> float:
    """Return the highest *high* price observed for the share class during *year*.

    Args:
        company_name (str): Company name.
        share_class_symbol (str): Share-class symbol.
        year (int): Fiscal year.

    Returns:
        float: Maximum quarterly high price.
    """
    return get_yearly_peak_price(company_name, share_class_symbol, year)


@_make_tool
def get_noise_metric_tool(company_name: str, metric_name: str) -> float:
    """Return an unrelated dummy metric (purely for noise / distraction).

    Args:
        company_name (str): Any valid company.
        metric_name (str): Arbitrary metric label.

    Returns:
        float: A meaningless numeric value.
    """
    return get_noise_metric(company_name, metric_name)

###############################################################################
#                       Public list of available tools                        #
###############################################################################

TOOLS = [
    list_companies_tool,
    list_share_classes_tool,
    list_quarter_descriptions_tool,
    get_quarter_price_high_tool,
    get_quarter_price_low_tool,
    compute_percentage_change_tool,
    # extras
    get_yearly_peak_price_tool,
    get_noise_metric_tool,
]
