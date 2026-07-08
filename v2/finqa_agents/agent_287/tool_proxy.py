from __future__ import annotations

"""tool_proxy.py
This module exposes the *exact* set of finance-domain helpers available in
`tools_augmented.py` as *smolagents*-compatible tools.

It simply wraps the lower-level functions with the `@_make_tool` decorator so
that `agent_runner.py` (and any user code) can plug them straight into a
`ToolCallingAgent`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# Import the raw helper functions ---------------------------------------------
from tools_augmented import (
    list_acquisitions,
    list_category_names,
    get_amount_for_category,
    get_balance_type,
    get_total_consideration,
    get_industry,
)

###############################################################################
#                                Wrappers                                     #
###############################################################################


@_make_tool
def list_acquisitions_tool() -> List[str]:
    """Return all acquisition names stored in the synthetic finance DB."""

    return list_acquisitions()


@_make_tool
def list_category_names_tool() -> List[str]:
    """Return every recognised asset or liability *category* name."""

    return list_category_names()


@_make_tool
def get_amount_for_category_tool(acquisition_name: str, category_name: str) -> float:
    """Return the signed amount (thousands of USD) for a category at an acquisition.

    Args:
        acquisition_name: Exact target name of the acquisition (e.g. "SICOM Systems, Inc.").
        category_name: Asset / liability category label (e.g. "total_identifiable_net_assets").

    Returns:
        Signed amount in thousands of US dollars (positive for assets, negative for liabilities).
    """

    return get_amount_for_category(acquisition_name, category_name)


@_make_tool
def get_balance_type_tool(category_name: str) -> str:
    """Tell whether *category_name* is classified as an asset or a liability.

    Args:
        category_name: Category label whose balance type is requested.

    Returns:
        "asset" or "liability".
    """

    return get_balance_type(category_name)


@_make_tool
def get_total_consideration_tool(acquisition_name: str) -> float:
    """Return the total purchase consideration (USD thousands) for an acquisition.

    Args:
        acquisition_name: Target name of the acquisition.

    Returns:
        Total consideration expressed in thousands of US dollars.
    """

    return get_total_consideration(acquisition_name)


@_make_tool
def get_industry_tool(acquisition_name: str) -> str:
    """Return the industry descriptor for an acquisition (mostly distraction).

    Args:
        acquisition_name: Target name of the acquisition.

    Returns:
        Industry label, e.g. "Software", "Industrial", etc.
    """

    return get_industry(acquisition_name)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_acquisitions_tool,
    list_category_names_tool,
    get_amount_for_category_tool,
    get_balance_type_tool,
    get_total_consideration_tool,
    get_industry_tool,
]
