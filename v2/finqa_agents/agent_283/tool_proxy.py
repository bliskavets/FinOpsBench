from __future__ import annotations

"""Tool proxy module
~~~~~~~~~~~~~~~~~~~~~
This file exposes the *exact* set of helper functions implemented in
``tools_augmented.py`` to the HuggingFace *smolagents* framework so that the
agent defined in ``agent_runner.py`` can invoke them.

Every public function from ``tools_augmented`` is wrapped with the
``@_make_tool`` decorator to generate the JSON-schema metadata that
*smolagents* needs for dynamic tool calling.  The decorated wrappers are then
collected in the ``TOOLS`` list, which is what ``agent_runner.py`` imports.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool  # decorator that registers tools

from tools_augmented import (
    list_acquisitions_by_acquirer,
    get_consideration_components,
    has_equity_component,
    get_equity_issuances,
    calculate_price_per_share,
)

###############################################################################
# Wrapped tool functions                                                      #
###############################################################################


@_make_tool
def list_acquisitions_by_acquirer_tool(acquirer: str) -> List[Dict[str, Any]]:
    """Return all acquisitions carried out by the specified *acquirer*.

    Args:
        acquirer: Name of the acquiring company (case-insensitive).

    Returns:
        A list of dictionaries, each containing:
            • id – Primary-key identifier of the deal (int)
            • target – Target company name (str)
            • acquisition_date – Closing date in ISO-8601 format (YYYY-MM-DD, str)
    """

    return list_acquisitions_by_acquirer(acquirer)


@_make_tool
def get_consideration_components_tool(acquisition_id: int) -> List[Dict[str, Any]]:
    """Return the consideration buckets (cash, equity, debt, …) for a deal.

    Args:
        acquisition_id: Primary-key id of the acquisition.

    Returns:
        A list where each element is a dictionary with keys:
            • component_type – e.g. "cash", "equity", "debt_assumed" (str)
            • amount – Dollar value in *thousands* of USD (float)
    """

    return get_consideration_components(acquisition_id)


@_make_tool
def has_equity_component_tool(acquisition_id: int) -> bool:
    """Determine whether the specified deal includes an equity component.

    Args:
        acquisition_id: Primary-key id of the acquisition.

    Returns:
        True if at least one equity component exists, otherwise False.
    """

    return has_equity_component(acquisition_id)


@_make_tool
def get_equity_issuances_tool(
    acquisition_id: int, *, share_class: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Retrieve detailed rows describing equity issuances for the deal.

    Args:
        acquisition_id: Primary-key id of the acquisition.
        share_class: Optional filter for a specific share class (e.g., "Common").
            The comparison is case-insensitive.  If *None*, all share classes
            are returned.

    Returns:
        A list of dictionaries with keys:
            • share_class – Share-class label (str)
            • shares_issued – Number of shares issued (int)
            • total_value – Aggregate fair value *in thousands of USD* (float)
    """

    return get_equity_issuances(acquisition_id, share_class=share_class)


@_make_tool
def calculate_price_per_share_tool(
    total_value: float, shares: int, precision: int = 1
) -> float:
    """Compute *price per share* and round to the desired precision.

    Args:
        total_value: Aggregate value of the shares (thousands of USD).
        shares: Number of shares issued.
        precision: Number of decimal places to round the result to (default **1**).

    Returns:
        The price per share rounded to *precision* decimal places.
    """

    return calculate_price_per_share(total_value, shares, precision)

###############################################################################
# Public list consumed by ``agent_runner.py``                                 #
###############################################################################

TOOLS = [
    list_acquisitions_by_acquirer_tool,
    get_consideration_components_tool,
    has_equity_component_tool,
    get_equity_issuances_tool,
    calculate_price_per_share_tool,
]
