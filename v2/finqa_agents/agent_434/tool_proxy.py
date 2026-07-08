from __future__ import annotations

"""tool_proxy.py – bridges the *raw* helper functions in tools_augmented.py
into JSON-schema aware smolagents Tool objects that can be consumed by
agent_runner.py.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import *domain* helper functions that actually talk to the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions,
    get_acquisition_region,
    get_asset_breakdown,
    get_assets_by_category,
    get_total_amount,
    get_tangible_asset_value,
    get_total_assets_value,
)

# ---------------------------------------------------------------------------
# One thin wrapper per helper – the @_make_tool decorator converts the plain
# Python function into a smolagents-compatible Tool object with automatic
# JSON schema generation.
# ---------------------------------------------------------------------------


@_make_tool
def list_acquisitions_tool() -> List[str]:
    """Return the names of all acquisitions present in the synthetic DB.

    Returns:
        Alphabetically sorted list of acquisition names.
    """

    return list_acquisitions()


@_make_tool
def get_acquisition_region_tool(acquisition_name: str) -> str:
    """Return the geographical region for *acquisition_name*.

    Args:
        acquisition_name: Human-readable name such as "GPAP Philippines".

    Returns:
        Region string, e.g. "Asia-Pacific".
    """

    return get_acquisition_region(acquisition_name)


@_make_tool
def get_asset_breakdown_tool(acquisition_name: str) -> Dict[str, float]:
    """Return mapping {asset_name -> amount} for all asset lines.

    Args:
        acquisition_name: Name that identifies the acquisition.

    Returns:
        Dictionary keyed by lower-case asset names; values are floats.
    """

    return get_asset_breakdown(acquisition_name)


@_make_tool
def get_assets_by_category_tool(acquisition_name: str, category_name: str) -> Dict[str, float]:
    """Filter an acquisition’s assets to a specific *category*.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).
        category_name: Category such as "Tangible" or "Intangible".

    Returns:
        Mapping of asset line → amount limited to the requested category.
    """

    return get_assets_by_category(acquisition_name, category_name=category_name)


@_make_tool
def get_total_amount_tool(asset_amount_mapping: Dict[str, float]) -> float:
    """Utility that sums the numeric values in *asset_amount_mapping*.

    Args:
        asset_amount_mapping: Dict produced by other tools (values must be numeric).

    Returns:
        Arithmetic sum of the mapping’s values.
    """

    return get_total_amount(asset_amount_mapping)


@_make_tool
def get_tangible_asset_value_tool(acquisition_name: str) -> float:
    """Return the aggregate *tangible* asset value for an acquisition.

    Args:
        acquisition_name: Acquisition whose tangible assets are to be aggregated.

    Returns:
        Total tangible asset value (float).
    """

    return get_tangible_asset_value(acquisition_name)


@_make_tool
def get_total_assets_value_tool(acquisition_name: str) -> float:
    """Return the amount recorded under the line item "total assets acquired".

    Args:
        acquisition_name: Acquisition name.

    Returns:
        Float amount representing total assets acquired.
    """

    return get_total_assets_value(acquisition_name)


# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_acquisitions_tool,
    get_acquisition_region_tool,
    get_asset_breakdown_tool,
    get_assets_by_category_tool,
    get_total_amount_tool,
    get_tangible_asset_value_tool,
    get_total_assets_value_tool,
]