from __future__ import annotations

"""tool_proxy.py – thin wrappers around the domain-specific helper
functions found in `tools_augmented.py` so that they can be consumed by
HuggingFace's *smolagents* library.

Each wrapper is decorated with `@_make_tool`, which turns a normal Python
function into a *Tool* object understood by *smolagents*.  The docstrings
explicitly document every parameter, because *smolagents* parses them at
runtime when deciding how to call a tool.
"""

from typing import List, Optional, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_segments,
    fetch_segment_id,
    fetch_financial_metric,
    get_segment_net_sales,
    get_consolidated_net_sales,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# 1️⃣  list_segments
# ---------------------------------------------------------------------------

@_make_tool
def list_segments_tool(category: Optional[str] = None) -> List[str]:
    """Return the names of business segments, optionally filtered by category.

    Args:
        category (Optional[str]): When provided (e.g. "core_operations" or
            "ancillary") the result is limited to segments that belong to that
            category.  When *None* all segment names are returned.

    Returns:
        List[str]: Alphabetically-sorted list of segment names.
    """
    return list_segments(category)


# ---------------------------------------------------------------------------
# 2️⃣  fetch_segment_id
# ---------------------------------------------------------------------------

@_make_tool
def fetch_segment_id_tool(segment_name: str) -> int:
    """Return the numeric *segment_id* for a given *segment_name*.

    Args:
        segment_name (str): Canonical name of the segment, e.g.
            "services_and_software".

    Returns:
        int: Internal identifier for the segment stored in the database.
    """
    return fetch_segment_id(segment_name)


# ---------------------------------------------------------------------------
# 3️⃣  fetch_financial_metric (generic accessor)
# ---------------------------------------------------------------------------

@_make_tool
def fetch_financial_metric_tool(segment_name: str, metric_code: str, year: int) -> Union[int, float]:
    """Return the amount (in millions) for a given (segment, metric, year).

    Args:
        segment_name (str): Segment whose metric is requested, e.g.
            "products_and_systems_integration".
        metric_code (str): Finance metric code – "NS" (Net Sales), "GP" (Gross
            Profit), or "OP" (Operating Profit).
        year (int): Fiscal year, such as 2017.

    Returns:
        Union[int, float]: Amount expressed in millions of currency units.
    """
    return fetch_financial_metric(segment_name, metric_code, year)


# ---------------------------------------------------------------------------
# 4️⃣  get_segment_net_sales (convenience wrapper for NS metric)
# ---------------------------------------------------------------------------

@_make_tool
def get_segment_net_sales_tool(year: int, segment_name: str) -> Union[int, float]:
    """Return Net Sales (in millions) for *segment_name* in *year*.

    Args:
        year (int): Fiscal year of interest (e.g. 2017).
        segment_name (str): Business segment, e.g. "services_and_software".

    Returns:
        Union[int, float]: Net Sales value in millions.
    """
    return get_segment_net_sales(year, segment_name)


# ---------------------------------------------------------------------------
# 5️⃣  get_consolidated_net_sales
# ---------------------------------------------------------------------------

@_make_tool
def get_consolidated_net_sales_tool(year: int, include_ancillary: bool = False) -> Union[int, float]:
    """Return consolidated Net Sales for *year*.

    Args:
        year (int): Fiscal year requested (e.g. 2017).
        include_ancillary (bool, optional):
            • False (default) – return the official consolidated figure stored
              in the DB.
            • True – recompute consolidated Net Sales by summing *all* segments
              including ancillary ones; this may yield a higher denominator.

    Returns:
        Union[int, float]: Consolidated Net Sales in millions.
    """
    return get_consolidated_net_sales(year, include_ancillary)


# ---------------------------------------------------------------------------
# 6️⃣  compute_percentage – small utility helper
# ---------------------------------------------------------------------------

@_make_tool
def compute_percentage_tool(numerator: Union[int, float], denominator: Union[int, float], decimals: int = 1) -> str:
    """Convert a ratio to a formatted percentage string.

    Args:
        numerator (Union[int, float]): Numerator of the fraction.
        denominator (Union[int, float]): Denominator of the fraction; must not
            be zero.
        decimals (int, optional): Number of decimal places to round to (default
            is 1).

    Returns:
        str: Percentage string such as "29.3%".
    """
    return compute_percentage(numerator, denominator, decimals)


# ---------------------------------------------------------------------------
#  📜  Aggregate the tool objects into the TOOLS list expected by agent_runner
# ---------------------------------------------------------------------------

TOOLS = [
    list_segments_tool,
    fetch_segment_id_tool,
    fetch_financial_metric_tool,
    get_segment_net_sales_tool,
    get_consolidated_net_sales_tool,
    compute_percentage_tool,
]
