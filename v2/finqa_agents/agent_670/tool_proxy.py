from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the same callable helpers defined in *tools_augmented.py* but wrapped
with the `@tool` decorator coming from HuggingFace **smolagents** so that
`agent_runner.py` can simply import the `TOOLS` list and hand it to a
`ToolCallingAgent`.

Important:  the *smolagents* library automatically inspects the signature and
**docstring** of each decorated function in order to build a JSON schema for
OpenAI-style tool calling.  Therefore **every argument must be explicitly
mentioned in the docstring** (otherwise an exception is raised at import
time).
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_restricted_stock_figure,
    get_esp_policy_value,
    compute_percentage_of_amount,
    format_million_amount,
    list_restricted_stock_figure_types,
    list_policy_names,
    get_misc_financial_metric,
)

###############################################################################
# Core tool wrappers                                                          #
###############################################################################


@_make_tool
def get_restricted_stock_figure_tool(year: int, figure_type: str) -> float:
    """Return the restricted-stock *figure* (in millions of USD) for a year.

    Args:
        year: Fiscal year to query (e.g. 2008).
        figure_type: Category of figure required – for example
            "expense", "unrecognised", "vested_value", etc.

    Returns:
        The requested amount expressed in millions of U.S. dollars.
    """

    return get_restricted_stock_figure(year, figure_type)


@_make_tool
def get_esp_policy_value_tool(policy_name: str) -> float:
    """Fetch a numeric parameter from the Employee Stock Purchase (ESP) policy.

    Args:
        policy_name: Name of the policy entry to retrieve, such as
            "max_purchase_percentage" or "lookback_discount_percent".

    Returns:
        The policy value as a float.
    """

    return get_esp_policy_value(policy_name)


@_make_tool
def compute_percentage_of_amount_tool(amount_million: float, percentage: float) -> float:
    """Calculate *percentage* % of *amount_million* (both in millions).

    Args:
        amount_million: Base monetary amount (millions of USD).
        percentage: Percentage to apply (e.g. 20 for 20 %).

    Returns:
        The resulting value in millions of USD, rounded to 4 decimal places.
    """

    return compute_percentage_of_amount(amount_million, percentage)


@_make_tool
def format_million_amount_tool(amount_million: float, precision: int = 2) -> str:
    """Format a monetary figure like "$ 1.23 million".

    Args:
        amount_million: Amount in millions of USD to format.
        precision: Number of decimal places to show (default is 2).

    Returns:
        Human-readable string representation of the amount.
    """

    return format_million_amount(amount_million, precision)

###############################################################################
# Auxiliary / distraction tool wrappers                                       #
###############################################################################


@_make_tool
def list_restricted_stock_figure_types_tool(year: Optional[int] = None) -> List[str]:
    """List distinct *figure_type* values available in the data set.

    Args:
        year: Optional fiscal year. If provided, only figure types present in
            that year are returned; if *None* (default) the list spans all
            years.

    Returns:
        A list of strings such as ["expense", "unrecognised", …].
    """

    return list_restricted_stock_figure_types(year)


@_make_tool
def list_policy_names_tool() -> List[str]:
    """Return all ESP plan policy names stored in the database.

    Args:
        None

    Returns:
        A list of policy-name strings.
    """

    return list_policy_names()


@_make_tool
def get_misc_financial_metric_tool(year: int, metric_name: str) -> float:
    """Retrieve an arbitrary metric from *misc_financials* (mostly a distractor).

    Args:
        year: Fiscal year to query (e.g. 2005).
        metric_name: Name of the metric, such as "roe" or "current_ratio".

    Returns:
        The metric value as a float.
    """

    return get_misc_financial_metric(year, metric_name)

###############################################################################
# Public list consumed by `agent_runner.py`                                   #
###############################################################################

TOOLS = [
    get_restricted_stock_figure_tool,
    get_esp_policy_value_tool,
    compute_percentage_of_amount_tool,
    format_million_amount_tool,
    list_restricted_stock_figure_types_tool,
    list_policy_names_tool,
    get_misc_financial_metric_tool,
]