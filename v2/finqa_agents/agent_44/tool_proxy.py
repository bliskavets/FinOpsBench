from __future__ import annotations

"""tool_proxy.py
This module exposes the **exact same** capabilities that exist inside
``tools_augmented.py`` but in the format required by *smolagents* – i.e.
functions decorated with `@smolagents.tools.tool` and collected into a
`TOOLS` list.  The *agent_runner.py* script simply imports this list and
feeds it to a `ToolCallingAgent`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the low-level primitives that actually touch the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_asset_classes_by_top_category,
    get_average_aus,
    get_total_long_term_aus,
    compute_percentage,
    # ––– distractions / auxiliary helpers –––
    list_regions,
    get_regional_aus,
    get_top_category_for_asset,
)

# ---------------------------------------------------------------------------
# 1️⃣  Useful tools needed for the correct reasoning chain
# ---------------------------------------------------------------------------

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of calendar years present in the AUS database."""

    return list_available_years()


@_make_tool
def get_asset_classes_by_top_category_tool(top_category: str) -> List[str]:
    """Return asset-class names that belong to *top_category* (case-insensitive).

    Args:
        top_category: Broad category label such as "long-term" or "liquidity".
    Returns:
        A list of asset-class names tagged with the supplied *top_category*.
    """

    return get_asset_classes_by_top_category(top_category)


@_make_tool
def get_average_aus_tool(year: int, asset_class: str) -> float:
    """Return the *average* AUS (in billions of USD) for a given year/asset.

    Args:
        year: Calendar year (e.g., 2015).
        asset_class: Asset-class name (e.g., "fixed income").
    Returns:
        Average AUS expressed in **billions** of U.S. dollars.
    """

    return get_average_aus(year, asset_class)


@_make_tool
def get_total_long_term_aus_tool(year: int) -> float:
    """Return the *total long-term* AUS (billions) for the specified year.

    Args:
        year: Calendar year whose long-term AUS is requested.
    Returns:
        Total long-term AUS in billions of USD.
    """

    return get_total_long_term_aus(year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Compute a fraction as a percentage string and append the "%" sign.

    Args:
        numerator: Value for the top of the ratio.
        denominator: Value for the bottom of the ratio.
        round_to: Decimal places to round to (default 0 → integer percentage).
    Returns:
        Percentage string (e.g., "57%" or "57.3%").
    """

    return compute_percentage(numerator, denominator, round_to)

# ---------------------------------------------------------------------------
# 2️⃣  Distraction / noise tools – they do NOT help with the target answer
#     but are exposed to mimic a realistic, noisy production environment.
# ---------------------------------------------------------------------------

@_make_tool
def list_regions_tool() -> List[str]:
    """List geographic regions contained in the database (irrelevant)."""

    return list_regions()


@_make_tool
def get_regional_aus_tool(year: int, region: str, asset_class: str) -> float:
    """Return *fabricated* regional AUS figures (decoy data).

    Args:
        year: Calendar year.
        region: Region name (e.g., "EMEA").
        asset_class: Asset-class name (e.g., "equity").
    Returns:
        Fabricated AUS value in billions of USD.
    """

    return get_regional_aus(year, region, asset_class)


@_make_tool
def get_top_category_for_asset_tool(asset_class: str) -> str:
    """Return the *top_category* label for a given asset class.

    Args:
        asset_class: Name of the asset class.
    Returns:
        The broad category string associated with the asset class.
    """

    return get_top_category_for_asset(asset_class)

# ---------------------------------------------------------------------------
# 3️⃣  Export the tools in the order we want the agent to see them
# ---------------------------------------------------------------------------

TOOLS = [
    # Core, genuinely useful tools
    list_available_years_tool,
    get_asset_classes_by_top_category_tool,
    get_average_aus_tool,
    get_total_long_term_aus_tool,
    compute_percentage_tool,
    # Distractions
    list_regions_tool,
    get_regional_aus_tool,
    get_top_category_for_asset_tool,
]
