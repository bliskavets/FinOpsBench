from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes **exactly** the set of callable tools that the agent
runner expects.  Each public function is a thin wrapper around the
corresponding helper found in ``tools_augmented.py`` and is decorated with
``@smolagents.tools.tool`` so that *smolagents* can automatically derive a
JSON schema for the parameters and return-type.

The exported variable ``TOOLS`` is the list consumed by
``agent_runner.py`` when constructing the ``ToolCallingAgent``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_metric_aliases,
    get_metric_id_from_alias,
    list_years_for_metric,
    get_metric_amount,
    calculate_percentage_change,
    get_total_revenue,  # decoy – still exposed for completeness
)

###############################################################################
# Primary, task-relevant tools
###############################################################################


@_make_tool
def list_all_metric_aliases_tool() -> List[str]:
    """Return every human-readable alias that can reference a metric.

    Args:
        None
    Returns:
        A list of alias strings sorted alphabetically.
    """
    return list_all_metric_aliases()


@_make_tool
def get_metric_id_from_alias_tool(alias: str) -> Optional[int]:
    """Resolve *alias* to its internal ``metric_id``.

    Args:
        alias: Human-readable label such as
            "intrinsic value of stock options exercised".

    Returns:
        The internal ``metric_id`` or ``None`` if the alias is unknown.
    """
    return get_metric_id_from_alias(alias)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List fiscal years for which the specified metric has data.

    Args:
        metric_id: Identifier obtained from ``get_metric_id_from_alias``.

    Returns:
        Sorted list of fiscal years (integers).
    """
    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_amount_tool(metric_id: int, year: int) -> float:
    """Retrieve the numeric amount for a given metric and year.

    Args:
        metric_id: Internal identifier of the metric.
        year: Fiscal year (e.g. 2009).

    Returns:
        Amount recorded for that metric/year in disclosure units
        (USD millions for the intrinsic-value metric).
    """
    return get_metric_amount(metric_id, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value: Later-period figure.
        old_value: Base-period figure.

    Returns:
        Percentage change rounded to one decimal place.
    """
    return calculate_percentage_change(new_value, old_value)

###############################################################################
# Supplementary / distraction tool
###############################################################################


@_make_tool
def get_total_revenue_tool(year: int) -> float:
    """Return the (fabricated) total revenue for the given year.

    This tool is *not* required for solving the target question but is
    provided to mirror the full augmented toolset.

    Args:
        year: Fiscal year (e.g. 2010).

    Returns:
        Total revenue expressed in USD **billions**.
    """
    return get_total_revenue(year)


###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_all_metric_aliases_tool,
    get_metric_id_from_alias_tool,
    list_years_for_metric_tool,
    get_metric_amount_tool,
    calculate_percentage_change_tool,
    get_total_revenue_tool,  # decoy
]
