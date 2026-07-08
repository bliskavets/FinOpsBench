from __future__ import annotations

# ---------------------------------------------------------------------------
# Standard-library imports
# ---------------------------------------------------------------------------
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from the synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_regions,
    fetch_region_metadata,
    fetch_period_info,
    fetch_total_benefit,
    fetch_yearly_breakdown,
    fetch_asset_allocations,
)

# ---------------------------------------------------------------------------
# smolagents decorator – turns plain callables into Tool objects
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# ⬇⬇  Tool wrappers exposed to the LLM agent  ⬇⬇                              #
###############################################################################


@_make_tool
def list_available_regions_tool() -> List[str]:
    """Return the names of every geographic region represented in the DB."""

    return list_available_regions()


@_make_tool
def fetch_region_metadata_tool(region_name: str) -> Dict[str, str]:
    """Return metadata (id, canonical name, two-letter code) for *region_name*.

    Args:
        region_name: Region name exactly as stored in the database (e.g. "u.s.").
    Returns:
        A dict with keys ``id``, ``name`` and ``code`` (all as strings).
    """

    return fetch_region_metadata(region_name)


@_make_tool
def fetch_period_info_tool(period_label: str) -> Dict[str, str]:
    """Translate a period label (e.g. "2024-2028") into its internal metadata.

    Args:
        period_label: Human-readable period label.
    Returns:
        Dict with keys ``id``, ``start_year`` and ``end_year`` (all strings).
    """

    return fetch_period_info(period_label)


@_make_tool
def fetch_total_benefit_tool(region_id: int, period_id: int) -> float:
    """Return total benefit-payment amount for the given region/period pair.

    Args:
        region_id: Numeric region identifier (from fetch_region_metadata).
        period_id: Numeric period identifier (from fetch_period_info).
    Returns:
        Total benefit payments as a float.
    """

    return fetch_total_benefit(region_id, period_id)


###############################################################################
# Supplementary / noise tools – not required for the optimal solution        #
###############################################################################


@_make_tool
def fetch_yearly_breakdown_tool(region_name: str, start_year: int, end_year: int) -> List[Tuple[int, float]]:
    """Return (year, amount) tuples for *region_name* between *start_year* and *end_year*.

    Args:
        region_name: Region name (e.g. "u.s.").
        start_year: First fiscal year (inclusive).
        end_year: Last fiscal year (inclusive).
    Returns:
        List of (year, amount) tuples ordered by year – primarily for validation.
    """

    return fetch_yearly_breakdown(region_name, start_year, end_year)


@_make_tool
def fetch_asset_allocations_tool(region_name: str) -> List[Tuple[str, float]]:
    """Return asset-allocation percentages for *region_name* (distractor tool).

    Args:
        region_name: Region name (e.g. "u.s.").
    Returns:
        List of (asset_type, allocation_pct) tuples.
    """

    return fetch_asset_allocations(region_name)


###############################################################################
# Public list consumed by agent_runner.py                                    #
###############################################################################

TOOLS = [
    list_available_regions_tool,
    fetch_region_metadata_tool,
    fetch_period_info_tool,
    fetch_total_benefit_tool,
    fetch_yearly_breakdown_tool,
    fetch_asset_allocations_tool,
]

__all__ = ["TOOLS"]