from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
This file exposes the *exact* same tool-set that exists in tools_augmented.py
so that the generic *agent_runner.py* script can import a single list –
`TOOLS` – and hand it to the HuggingFace **smolagents** `ToolCallingAgent`.

Each public function from *tools_augmented.py* is wrapped with
`@smolagents.tools.tool` (aliased here as `_make_tool`) so that the agent is
able to discover the parameter schema and docstring for automatic tool
calling.
"""

from typing import List, Optional, Union

from tools_augmented import (
    list_acquisitions_with_asset,
    get_asset_amount_for_acquisition,
    get_asset_useful_life,
    get_acquisition_region,
    list_all_asset_types,
)

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#                           Tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_acquisitions_with_asset_tool(asset_type: str) -> List[str]:
    """Return every acquisition that contains the specified *asset_type*.

    Args:
        asset_type: Label of the intangible asset – e.g. "customer-related intangible assets".

    Returns:
        Alphabetically sorted list with the names of business combinations that
        recorded *asset_type* in the purchase-price allocation.
    """

    return list_acquisitions_with_asset(asset_type)


@_make_tool
def get_asset_amount_for_acquisition_tool(acquisition_name: str, asset_type: str) -> Union[float, None]:
    """Return the amount (in thousands of USD) allocated to an asset for a given acquisition.

    Args:
        acquisition_name: Name of the business combination (case-insensitive).
        asset_type:       Intangible-asset label being queried.

    Returns:
        Monetary amount in *thousands* of USD, or ``null`` when the asset is
        not present for that acquisition.
    """

    return get_asset_amount_for_acquisition(acquisition_name, asset_type)  # type: ignore[return-value]


@_make_tool
def get_asset_useful_life_tool(asset_type: str) -> Union[int, None]:
    """Retrieve the amortisation period (years) for a particular asset type.

    Args:
        asset_type: Intangible-asset label – e.g. "software".

    Returns:
        Useful life in **years**. ``0`` denotes non-amortisable assets;
        ``null`` is returned if the asset type is unknown.
    """

    return get_asset_useful_life(asset_type)  # type: ignore[return-value]


# -------------------------- Supplementary tools ---------------------------

@_make_tool
def get_acquisition_region_tool(acquisition_name: str) -> Optional[str]:
    """Return the geographical region tag (e.g., "APAC", "EMEA") for an acquisition.

    Args:
        acquisition_name: Name of the business combination (case-insensitive).

    Returns:
        Region string or ``null`` if not found.
    """

    return get_acquisition_region(acquisition_name)  # type: ignore[return-value]


@_make_tool
def list_all_asset_types_tool() -> List[str]:
    """List every distinct asset type present in the synthetic database.

    Returns:
        Alphabetically sorted list of asset-type strings. Primarily useful for
        exploratory analysis – **not required** to answer the primary question.
    """

    return list_all_asset_types()


# ---------------------------------------------------------------------------
#                               Tool registry
# ---------------------------------------------------------------------------

TOOLS = [
    list_acquisitions_with_asset_tool,
    get_asset_amount_for_acquisition_tool,
    get_asset_useful_life_tool,
    get_acquisition_region_tool,
    list_all_asset_types_tool,
]
