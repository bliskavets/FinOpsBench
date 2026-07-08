from __future__ import annotations

"""tool_proxy.py

Expose the finance-domain helper functions from `tools_augmented.py` as
smolagents-compatible tools.  The only responsibility of this file is to wrap
those helper functions with the `@tool` decorator provided by *smolagents* and
publish them through the module-level list `TOOLS`, which is imported by
`agent_runner.py`.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_asset_ids_by_year_and_type,
    get_asset_valuation,
    get_asset_metric,
    list_asset_types_for_year,
    get_all_metrics_for_asset,
)

###############################################################################
#                            Tool-wrapper functions                           #
###############################################################################

@_make_tool
def list_asset_ids_by_year_and_type_tool(year: int, asset_type: str) -> List[int]:
    """Return the asset_id integers that match *year* and *asset_type*.

    Args:
        year: Fiscal year (e.g. ``2008``).
        asset_type: Descriptive asset-type string (e.g. ``"foreign_currency_net_assets"``).

    Returns:
        A list containing the matching IDs (can be empty).
    """

    return list_asset_ids_by_year_and_type(year, asset_type)


@_make_tool
def get_asset_valuation_tool(asset_id: int) -> float:
    """Return the valuation (in millions of USD) of the specified asset.

    Args:
        asset_id: Primary-key identifier of the asset.

    Returns:
        Valuation expressed in millions of U.S. dollars.
    """

    return float(get_asset_valuation(asset_id))


@_make_tool
def get_asset_metric_tool(asset_id: int, metric_name: str) -> float:
    """Return the numeric value for *metric_name* attached to *asset_id*.

    Args:
        asset_id: Identifier of the asset.
        metric_name: Name of the metric, e.g. ``"percentage_of_total"``.

    Returns:
        The metric value as ``float``.
    """

    return float(get_asset_metric(asset_id, metric_name))


# --------------------------- supplementary tools --------------------------- #

@_make_tool
def list_asset_types_for_year_tool(year: int) -> List[str]:
    """List distinct ``asset_type`` strings for the given year.

    Args:
        year: Fiscal year of interest.

    Returns:
        List of asset-type strings.
    """

    return list_asset_types_for_year(year)


@_make_tool
def get_all_metrics_for_asset_tool(asset_id: int) -> Dict[str, float]:
    """Return every metric (name ➔ value) stored for *asset_id*.

    Args:
        asset_id: The asset identifier.

    Returns:
        Dictionary mapping metric names to float values.
    """

    return get_all_metrics_for_asset(asset_id)

###############################################################################
#                            Public tool registry                            #
###############################################################################

TOOLS = [
    list_asset_ids_by_year_and_type_tool,
    get_asset_valuation_tool,
    get_asset_metric_tool,
    # exploratory helpers
    list_asset_types_for_year_tool,
    get_all_metrics_for_asset_tool,
]
