from __future__ import annotations

"""tool_proxy.py

This module exposes the *exact* same high-level helpers that exist in
`tools_augmented.py`, but wrapped with HuggingFace **smolagents**
`@tool` decorator so that `agent_runner.py` can import a ready-made
`TOOLS` list and pass it directly to a `ToolCallingAgent`.
"""

from typing import Dict, List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    resolve_metric_alias,
    get_metric_value,
    calculate_percentage_change,
    list_metrics_by_category,
    get_commentary_for_year,
)

###############################################################################
# Tool wrappers (each one will be converted to a `Tool` object by smolagents) #
###############################################################################

@_make_tool
def resolve_metric_alias_tool(alias: str) -> Dict[str, Union[int, str]]:  # noqa: D401
    """Resolve a metric *alias* to its canonical identifier & name.

    Args:
        alias: Human-readable alias such as "DSO" (case-insensitive).

    Returns:
        A dict with two keys:
            • ``metric_id`` – internal integer identifier.
            • ``official_name`` – canonical metric name.
    """

    return resolve_metric_alias(alias)


@_make_tool
def get_metric_value_tool(metric_id: int, fiscal_year: int) -> float:  # noqa: D401
    """Fetch the numeric value for a given metric/year pair.

    Args:
        metric_id: Internal identifier obtained from ``resolve_metric_alias_tool``.
        fiscal_year: Four-digit fiscal year (e.g., 2015).

    Returns:
        The numeric value stored in the database for the specified
        (metric_id, fiscal_year).
    """

    return get_metric_value(metric_id, fiscal_year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> str:  # noqa: D401,E501
    """Calculate and format the percentage change from *old_value* → *new_value*.

    Args:
        new_value: More recent period's value.
        old_value: Prior period's value.
        decimals: Number of decimal places to round to (default 1).

    Returns:
        A string like "14.3%" representing the percentage change.
    """

    return calculate_percentage_change(new_value, old_value, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal reasoning
# ---------------------------------------------------------------------------


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:  # noqa: D401
    """List all official metric names belonging to a *category*.

    Args:
        category: Category name (case-insensitive), e.g., "Working-Capital".

    Returns:
        A list of official metric names in the requested category.
    """

    return list_metrics_by_category(category)


@_make_tool
def get_commentary_for_year_tool(metric_alias: str, fiscal_year: int) -> str:  # noqa: D401
    """Retrieve stored analyst commentary for a metric/year, if available.

    Args:
        metric_alias: Human-readable alias of the metric (e.g., "DSO").
        fiscal_year: Four-digit fiscal year.

    Returns:
        Analyst commentary text.  Raises ``ValueError`` if no note exists.
    """

    return get_commentary_for_year(metric_alias, fiscal_year)


# ---------------------------------------------------------------------------
# Public list imported by `agent_runner.py`                                   
# ---------------------------------------------------------------------------

TOOLS = [
    resolve_metric_alias_tool,
    get_metric_value_tool,
    calculate_percentage_change_tool,
    list_metrics_by_category_tool,
    get_commentary_for_year_tool,
]
