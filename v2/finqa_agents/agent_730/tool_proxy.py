from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Smol-agents needs every exposed tool to carry a *fully-specified* docstring so
that it can convert the function signature into an OpenAI-function JSON
schema.  In particular, every argument present in the signature **must be
listed** in an ``Args:`` block (the absence of which caused the previous
DocstringParsingException).

This file wraps the core helpers from ``tools_augmented.py`` with the required
``@smolagents.tools.tool`` decorator and supplies complete docstrings.  The
resulting list of callable tool objects is exported via the module-level
variable ``TOOLS`` which is imported by ``agent_runner.py``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions                                           
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    list_regions_for_segment_year,
    get_segment_region_sales_raw,
    convert_to_usd,
    compute_percentage,
    get_segment_total_sales_native,  # optional (decoy)
    list_all_regions,                # optional (decoy)
)

# ---------------------------------------------------------------------------
# Smol-agents compatible wrappers                                            
# ---------------------------------------------------------------------------


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the list of business-segment names contained in the database.

    Args:
    Returns:
        List[str]: Example – ["Consumer Packaging", "Pulp", ...]
    """
    return list_business_segments()


@_make_tool
def list_regions_for_segment_year_tool(segment: str, year: int) -> List[str]:
    """List all regions that have sales for the given *segment* and *year*.

    Args:
        segment (str): Business-segment name (e.g. "Consumer Packaging").
        year (int): Fiscal year (e.g. 2014).

    Returns:
        List[str]: Region names, ordered alphabetically.
    """
    return list_regions_for_segment_year(segment, year)


@_make_tool
def get_segment_region_sales_raw_tool(segment: str, region: str, year: int) -> Tuple[float, str]:
    """Retrieve raw sales for a *segment*/*region*/*year* triple.

    Args:
        segment (str): Segment name.
        region (str): Region name.
        year   (int): Fiscal year.

    Returns:
        Tuple[float, str]: ``(amount_million, currency_code)`` where
            • *amount_million* – numeric sales amount expressed in millions of the *original* currency.
            • *currency_code* – ISO currency code (e.g. "USD", "EUR").
    """
    return get_segment_region_sales_raw(segment, region, year)


@_make_tool
def convert_to_usd_tool(amount_million: float, currency: str, year: int) -> float:
    """Convert *amount_million* from *currency* to millions of **USD**.

    Args:
        amount_million (float): Amount expressed in millions of the original currency.
        currency (str): ISO currency code of the original amount (case-insensitive).
        year (int): Fiscal year that determines the FX rate to apply.

    Returns:
        float: Amount expressed in millions of US dollars.
    """
    return convert_to_usd(amount_million, currency, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> int:
    """Compute the percentage represented by *part* of *whole*.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value (**must not be zero**).

    Returns:
        int: Percentage value rounded to the nearest whole number.
    """
    return compute_percentage(part, whole)


# ────────────────────────────────────────────────────────────────────────────
# Optional / distraction tools                                               
# ────────────────────────────────────────────────────────────────────────────


@_make_tool
def get_segment_total_sales_native_tool(segment: str, year: int) -> List[Tuple[str, float]]:
    """Aggregate sales for *segment*/*year* grouped by *native* currency.

    Args:
        segment (str): Business-segment name.
        year (int): Fiscal year.

    Returns:
        List[Tuple[str, float]]: A list of ``(currency_code, amount_million)``
        pairs.  If the segment has sales in multiple currencies, multiple
        tuples will be returned.
    """
    return get_segment_total_sales_native(segment, year)


@_make_tool
def list_all_regions_tool() -> List[str]:
    """Return the names of **all** regions defined in the database.

    Args:
    Returns:
        List[str]: Region names (e.g. ["Asia", "Europe", "North America", ...]).
    """
    return list_all_regions()


# ---------------------------------------------------------------------------
# Public list consumed by ``agent_runner.py``                                
# ---------------------------------------------------------------------------

TOOLS = [
    list_business_segments_tool,
    list_regions_for_segment_year_tool,
    get_segment_region_sales_raw_tool,
    convert_to_usd_tool,
    compute_percentage_tool,
    # optional / distraction tools
    get_segment_total_sales_native_tool,
    list_all_regions_tool,
]
