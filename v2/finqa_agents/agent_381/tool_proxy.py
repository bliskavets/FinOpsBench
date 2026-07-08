from __future__ import annotations

"""Smol-agents compatible *tool proxy* that exposes the augmented finance
helper functions as decorated tools.  The agent_runner.py script imports the
``TOOLS`` list from this module and feeds it to a ``ToolCallingAgent``.

Each wrapper simply forwards the call to the real implementation living in
``tools_augmented.py`` but carries an explicit doc-string so that
smol-agents can derive the JSON schema of its arguments & return value.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

import tools_augmented as _impl  # underlying implementation layer

###############################################################################
# Wrappers – one per public helper in *tools_augmented.py*                    #
###############################################################################

@_make_tool
def list_all_asset_categories_tool() -> List[str]:
    """Return *every* asset category stored in the synthetic finance DB.

    Returns:
        List of canonical category names (tangible **and** intangible).
    """

    return _impl.list_all_asset_categories()


@_make_tool
def list_intangible_asset_categories_tool() -> List[str]:
    """Return only the *intangible* asset categories.

    Returns:
        List of canonical names of intangible asset categories.
    """

    return _impl.list_intangible_asset_categories()


@_make_tool
def list_aliases_for_category_tool(category_name: str) -> List[str]:
    """List alternative labels registered for a given asset category.

    Args:
        category_name: Canonical name of the asset category.

    Returns:
        List of alias strings that map to ``category_name``.
    """

    return _impl.list_aliases_for_category(category_name)


@_make_tool
def resolve_alias_to_category_tool(alias_name: str) -> str:
    """Resolve an *alias* to its canonical asset-category name.

    Args:
        alias_name: Alias label (case-insensitive).

    Returns:
        Canonical category name corresponding to the alias.
    """

    return _impl.resolve_alias_to_category(alias_name)


@_make_tool
def list_available_metrics_tool(category_name: str) -> List[str]:
    """Return the metric names stored for ``category_name``.

    Args:
        category_name: Canonical asset-category name.

    Returns:
        List of metric identifiers (e.g. ``weighted_average_useful_life``).
    """

    return _impl.list_available_metrics(category_name)


@_make_tool
def get_category_metric_tool(category_name: str, metric_name: str) -> List[Any]:
    """Fetch the ``value`` and ``unit`` of a metric for the given category.

    Args:
        category_name: Canonical asset-category name.
        metric_name:   Name of the metric to retrieve.

    Returns:
        Two-element list ``[value, unit]`` where ``value`` is ``float`` and
        ``unit`` is ``str`` (e.g. ``[7.0, 'years']``).
    """

    value, unit = _impl.get_category_metric(category_name, metric_name)
    return [value, unit]


@_make_tool
def inverse_as_percentage_tool(value: float, decimals: int = 1) -> str:
    """Return ``1 / value`` expressed as a percentage string.

    Args:
        value:     Denominator – must be non-zero.
        decimals:  Number of decimal places to round to (default **1**).

    Returns:
        Percentage string such as ``"14.3%"``.
    """

    return _impl.inverse_as_percentage(value, decimals=decimals)


@_make_tool
def get_quarterly_financials_tool(line_item: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """Retrieve quarterly statement amounts for ``line_item`` (distractor tool).

    Args:
        line_item:  Statement line item (e.g. ``"revenue"``).
        start_date: Inclusive ISO date (YYYY-MM-DD).
        end_date:   Inclusive ISO date (YYYY-MM-DD).

    Returns:
        List of dictionaries with ``period_end`` (str) and ``amount_usd`` (float).
    """

    from datetime import date

    sd = date.fromisoformat(start_date)
    ed = date.fromisoformat(end_date)

    return _impl.get_quarterly_financials(line_item, sd, ed)

###############################################################################
# Public list imported by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_all_asset_categories_tool,
    list_intangible_asset_categories_tool,
    list_aliases_for_category_tool,
    resolve_alias_to_category_tool,
    list_available_metrics_tool,
    get_category_metric_tool,
    inverse_as_percentage_tool,
    get_quarterly_financials_tool,  # red-herring but exposed
]
