from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrappers around tools_augmented

This file exposes **exactly** the same set of public utilities that live in
`tools_augmented.py`, but decorated with `@smolagents.tools.tool` so that the
`ToolCallingAgent` constructed in *agent_runner.py* can discover their JSON
schemas automatically.

Every wrapper does nothing more than forward the call to the real implementation
while providing a detailed Google-style docstring (required by *smolagents*).
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Re-exported business-logic functions – the real work happens here
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    get_segment_id,
    list_goodwill_years_for_segment,
    get_goodwill_balance,
    compute_percentage_change,
    get_impairment_loss,
    fetch_intangible_asset_mix,
)

###############################################################################
# Primary analytics tools
###############################################################################

@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return all business segments that have goodwill data on record.

    Example return value: ``["Balance Sheet Management", "Trading & Investing"]``

    Args:
        None
    Returns:
        Alphabetically-sorted list of segment names present in the database.
    """

    return list_available_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a human-readable *segment_name* to its internal numeric id.

    Args:
        segment_name: Name of the segment as it appears in disclosure tables –
            e.g., ``"Trading & Investing"``.
    Returns:
        Integer identifier used as a foreign key inside the database.
    """

    return get_segment_id(segment_name)


@_make_tool
def list_goodwill_years_for_segment_tool(segment_name: str) -> List[int]:
    """List fiscal years for which goodwill balances exist for *segment_name*.

    Args:
        segment_name: Business segment of interest.
    Returns:
        A list of fiscal years (ascending) that have stored goodwill carrying
        values for the requested segment.
    """

    return list_goodwill_years_for_segment(segment_name)


@_make_tool
def get_goodwill_balance_tool(segment_name: str, year: int) -> int:
    """Fetch the goodwill carrying value for a given segment and year.

    Args:
        segment_name: Human-readable business segment name.
        year: Fiscal year (e.g., ``2013``).
    Returns:
        Goodwill carrying value expressed in whole dollars (not thousands).
    """

    return get_goodwill_balance(segment_name, year)


@_make_tool
def compute_percentage_change_tool(start_value: int | float, end_value: int | float) -> int:
    """Compute the rounded percent change from *start_value* to *end_value*.

    Args:
        start_value: Baseline numeric value.
        end_value:   Comparative numeric value.
    Returns:
        Percentage change rounded to the nearest whole number.  Sign follows
        mathematical convention – negative when the value decreased.
    """

    return compute_percentage_change(start_value, end_value)

###############################################################################
# Supplementary / distraction tools – not required for the core task
###############################################################################

@_make_tool
def get_impairment_loss_tool(segment_name: str, year: int) -> Tuple[int, str]:
    """Return the impairment loss amount for *segment_name* in *year* (decoy).

    Args:
        segment_name: Business segment name.
        year: Fiscal year.
    Returns:
        A tuple ``(loss_amount, description)`` where *loss_amount* is an int in
        whole dollars.  The description is a short human-readable sentence.
    """

    return get_impairment_loss(segment_name, year)


@_make_tool
def fetch_intangible_asset_mix_tool(year: int) -> Dict[str, int]:
    """Retrieve a breakdown of other intangible assets carried in *year*.

    Provided largely as a red herring; **not needed** for the goodwill change
    calculation, but available for completeness.

    Args:
        year: Fiscal year (e.g., ``2014``).
    Returns:
        Mapping ``{asset_type: carrying_value}`` with values in whole dollars.
    """

    return fetch_intangible_asset_mix(year)


# ---------------------------------------------------------------------------
# Aggregate the wrapper callables in the order we want to expose them.
# *agent_runner.py* expects this symbol.
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_segments_tool,
    get_segment_id_tool,
    list_goodwill_years_for_segment_tool,
    get_goodwill_balance_tool,
    compute_percentage_change_tool,
    get_impairment_loss_tool,
    fetch_intangible_asset_mix_tool,
]