from __future__ import annotations

"""tool_proxy.py – bridges *tools_augmented.py* with HuggingFace **smolagents**.

This file exposes each low-level helper from `tools_augmented` as a
`smolagents` *tool* so that an LLM can call them via the ToolCallingAgent used
in `agent_runner.py`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying Python helpers that talk to the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (  # isort: skip
    fetch_segment_id as _fetch_segment_id,
    fetch_asset_type_id as _fetch_asset_type_id,
    fetch_useful_life_metric as _fetch_useful_life_metric,
    list_available_metric_names as _list_available_metric_names,
    list_asset_types_for_segment as _list_asset_types_for_segment,
)

###############################################################################
# 1.  Thin wrappers that turn pure-Python helpers into *smolagents* tools     #
###############################################################################

@_make_tool
def fetch_segment_id(name: str) -> int:
    """Return the numeric ID of a business segment.

    Args:
        name: Exact segment name (case-insensitive), e.g. "Transportation and Construction Solutions".

    Returns:
        Internal integer identifier of the segment.
    """

    return _fetch_segment_id(name)


@_make_tool
def fetch_asset_type_id(asset_type_name: str) -> int:
    """Return the numeric ID of an asset-type label (e.g. "software").

    Args:
        asset_type_name: Human-readable asset-type name (case-insensitive).

    Returns:
        Internal integer identifier of the asset type.
    """

    return _fetch_asset_type_id(asset_type_name)


@_make_tool
def fetch_useful_life_metric(
    segment_id: int,
    asset_type_id: int,
    metric_name: str = "weighted_average",
) -> int:
    """Return the specified useful-life metric (in years) for a segment/asset pair.

    Args:
        segment_id: Numeric segment identifier obtained via ``fetch_segment_id``.
        asset_type_id: Numeric asset-type identifier obtained via ``fetch_asset_type_id``.
        metric_name: Metric name (default: "weighted_average").

    Returns:
        Metric value expressed in whole years.
    """

    return _fetch_useful_life_metric(segment_id, asset_type_id, metric_name)


@_make_tool
def list_available_metric_names() -> List[str]:
    """List all distinct metric names present in the database (sorted)."""

    return _list_available_metric_names()


@_make_tool
def list_asset_types_for_segment(segment_name: str) -> List[str]:
    """Return every asset-type name that has metrics for the given segment.

    Args:
        segment_name: Human-readable segment name.

    Returns:
        Alphabetically sorted list of asset-type names available for that segment.
    """

    return _list_asset_types_for_segment(segment_name)

###############################################################################
# 2.  Register tools – order can matter for some naïve planning agents       #
###############################################################################

TOOLS = [
    fetch_segment_id,
    fetch_asset_type_id,
    fetch_useful_life_metric,
    list_available_metric_names,
    list_asset_types_for_segment,
]
