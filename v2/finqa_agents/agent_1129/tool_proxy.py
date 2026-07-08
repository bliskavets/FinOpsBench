from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the *domain* functions implemented in ``tools_augmented.py``
through thin wrappers that are decorated with
``@smolagents.tools.tool`` so that HuggingFace's *smolagents* library can
build the JSON tool schemas automatically.

The list named ``TOOLS`` is imported by ``agent_runner.py`` and therefore must
contain **every** callable that the agent should have access to.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Import the underlying business-logic helpers (non-decorated)               
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisition_targets as _list_acquisition_targets,
    find_acquisition_by_name as _find_acquisition_by_name,
    get_total_purchase_price as _get_total_purchase_price,
    list_components_for_acquisition as _list_components_for_acquisition,
    get_component_amount as _get_component_amount,
    calculate_ratio as _calculate_ratio,
    to_percent as _to_percent,
    average_goodwill_percentage_across_all_acquisitions as _avg_goodwill_pct,
)

###############################################################################
#                        Thin wrappers for *smolagents*                       #
###############################################################################

@_make_tool
def list_acquisition_targets() -> List[str]:
    """Return every acquisition target name stored in the SQLite database."""
    return _list_acquisition_targets()


@_make_tool
def find_acquisition_by_name(keyword: str) -> List[Tuple[int, str]]:
    """Search for acquisitions whose *target* contains ``keyword`` (case-insensitive).

    Args:
        keyword: Sub-string expected to appear in the acquisition target name
                  – e.g. "greenline".

    Returns:
        List of ``(acquisition_id, full_target_name)`` tuples matching the query.
    """
    return _find_acquisition_by_name(keyword)


@_make_tool
def get_total_purchase_price(acquisition_id: int) -> float:
    """Return the total purchase price (USD) for the specified acquisition.

    Args:
        acquisition_id: Primary-key of the acquisition.

    Returns:
        Purchase price expressed in U.S. dollars.
    """
    return _get_total_purchase_price(acquisition_id)


@_make_tool
def list_components_for_acquisition(
    acquisition_id: int, category: Optional[str] = None
) -> List[str]:
    """List component names linked to an acquisition.

    Args:
        acquisition_id: Acquisition identifier.
        category: Optional category filter (e.g. "goodwill", "assets").  If
                   ``None`` no category filter is applied.

    Returns:
        Alphabetically-sorted component names that satisfy the criteria.
    """
    return _list_components_for_acquisition(acquisition_id, category)


@_make_tool
def get_component_amount(acquisition_id: int, component_name: str) -> float:
    """Retrieve the dollar amount assigned to *component_name* within an acquisition.

    Args:
        acquisition_id: Acquisition identifier.
        component_name: Exact component name, e.g. "goodwill".

    Returns:
        Monetary amount (liabilities may be negative).
    """
    return _get_component_amount(acquisition_id, component_name)


@_make_tool
def calculate_ratio(numerator: float, denominator: float) -> float:
    """Return ``numerator / denominator`` while guarding against divide-by-zero.

    Args:
        numerator: The number on the top of the fraction.
        denominator: The number on the bottom of the fraction (must not be 0).

    Returns:
        The resulting ratio as a float.
    """
    return _calculate_ratio(numerator, denominator)


@_make_tool
def to_percent(ratio: float, decimals: int = 1) -> float:
    """Convert a ratio (e.g. 0.693) into a percentage (e.g. 69.3).

    Args:
        ratio: The ratio to convert.
        decimals: Number of decimal places to round to (default 1).

    Returns:
        Percentage representation rounded accordingly.
    """
    return _to_percent(ratio, decimals)


# ----------------------------  Distraction tool  ----------------------------

@_make_tool
def average_goodwill_percentage_across_all_acquisitions() -> float:
    """Return the *average* goodwill-to-purchase-price percentage across **all** acquisitions.

    This utility is irrelevant to the current primary task and merely serves
    as a distractor capability.
    """
    return _avg_goodwill_pct()


# ---------------------------------------------------------------------------
#  Collective export expected by agent_runner.py                              
# ---------------------------------------------------------------------------

TOOLS = [
    list_acquisition_targets,
    find_acquisition_by_name,
    get_total_purchase_price,
    list_components_for_acquisition,
    get_component_amount,
    calculate_ratio,
    to_percent,
    average_goodwill_percentage_across_all_acquisitions,
]
