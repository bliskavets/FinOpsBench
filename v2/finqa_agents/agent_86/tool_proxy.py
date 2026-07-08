from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper that exposes the database-access helpers contained in
``tools_augmented.py`` as *smolagents* compatible tools.  The agent_runner.py
script simply imports the ``TOOLS`` list defined below and passes the wrapped
objects to a ``ToolCallingAgent``.

Each wrapper:
1. Imports the underlying helper from *tools_augmented.py*.
2. Adds a Google-style docstring so that *smolagents* can autogenerate a JSON
   schema for the function signature.
3. Is decorated with ``@_make_tool`` (an alias for
   ``smolagents.tools.tool``) which turns the plain Python function into a
   ``Tool`` instance understood by the framework.
"""

from typing import List, Optional, Union

from tools_augmented import (
    list_fiscal_years,
    list_plan_categories,
    get_plan_category_id,
    list_metrics_for_pair,
    get_metric_value,
    get_weighted_average_price,
    is_category_approved,
)

# ``tool`` is re-exported under various names by *smolagents*; we create a
# local alias that mirrors the example provided in the prompt.
from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools (required for solving the task)                                  #
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the disclosure database.

    Args:
        None
    Returns:
        List[int]: Ascending list of fiscal-year integers (e.g. ``[2004, 2005]``).
    """
    return list_fiscal_years()


@_make_tool
def list_plan_categories_tool() -> List[str]:
    """Return the names of all equity-plan categories that exist.

    Args:
        None
    Returns:
        List[str]: Category names such as ``"approved"`` or ``"total"``.
    """
    return list_plan_categories()


@_make_tool
def get_plan_category_id_tool(name: str) -> Optional[int]:
    """Translate a category *name* into its internal identifier.

    Args:
        name (str): Plan-category name (e.g. ``"total"``).
    Returns:
        Optional[int]: Numeric identifier if found, otherwise ``None``.
    """
    return get_plan_category_id(name)


@_make_tool
def list_metrics_for_pair_tool(year: int, category_name: str) -> List[str]:
    """List every metric stored for a given (year, category) pair.

    Args:
        year (int): Fiscal year (e.g. 2006).
        category_name (str): Category name (e.g. ``"total"``).
    Returns:
        List[str]: Metric identifiers such as ``"to_be_issued"``.
    """
    return list_metrics_for_pair(year, category_name)


@_make_tool
def get_metric_value_tool(
    year: int, category_name: str, metric_name: str
) -> Optional[Union[int, float]]:
    """Return the numeric value of a metric for a (year, category) pair.

    Args:
        year (int): Fiscal year.
        category_name (str): Category name.
        metric_name (str): Metric identifier.
    Returns:
        Optional[int | float]: Metric value or ``None`` if absent.
    """
    return get_metric_value(year, category_name, metric_name)


###############################################################################
# Supplementary / potentially distracting tools                               #
###############################################################################


@_make_tool
def get_weighted_average_price_tool(year: int, category_name: str) -> Optional[float]:
    """Return the weighted-average exercise price (noise metric).

    Args:
        year (int): Fiscal year.
        category_name (str): Category name.
    Returns:
        Optional[float]: Weighted-average price or ``None`` if not recorded.
    """
    return get_weighted_average_price(year, category_name)


@_make_tool
def is_category_approved_tool(category_name: str) -> Optional[bool]:
    """Tell whether a plan category was approved by security holders.

    Args:
        category_name (str): Category name.
    Returns:
        Optional[bool]: ``True`` if approved, ``False`` if not, ``None`` if unknown.
    """
    return is_category_approved(category_name)


###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    list_plan_categories_tool,
    get_plan_category_id_tool,
    list_metrics_for_pair_tool,
    get_metric_value_tool,
    get_weighted_average_price_tool,  # distraction / optional
    is_category_approved_tool,        # distraction / optional
]