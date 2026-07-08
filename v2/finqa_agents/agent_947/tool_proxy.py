from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-helper functions defined in *tools_augmented.py* as
*smolagents* tools.  Each helper is wrapped in a light function decorated with
`@_make_tool`; these wrappers provide the detailed docstrings that smolagents
requires to auto-generate JSON schemas for tool calling.

The list `TOOLS` (exported at the bottom) is what *agent_runner.py* imports.
"""

from typing import List, Any

# ---------------------------------------------------------------------------
# 1️⃣  Import the business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_all_segment_names,
    get_segment_id_by_name,
    get_financial_metric_value,
    get_share_snapshot_id,
    get_segment_share_percent_from_snapshot,
    list_regions,
    get_region_sales,
    compute_consolidated_sales_millions,
)

# ---------------------------------------------------------------------------
# 2️⃣  Import the smolagents decorator – fall back to a no-op when the real
#     library is not present so that this module can still be imported in an
#     offline evaluation setting.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – offline / stub execution

    def _make_tool(fn):  # type: ignore
        """Fallback that simply returns the original function unchanged."""

        return fn

# ---------------------------------------------------------------------------
# 3️⃣  Thin wrappers with verbose docstrings (all *Args* documented!)
# ---------------------------------------------------------------------------


@_make_tool
def get_all_segment_names_tool() -> List[str]:
    """Return a list containing **all** business-segment names stored in the DB.

    Args:
        None
    Returns:
        A list with the segment names as strings, ordered alphabetically.
    """

    return get_all_segment_names()


@_make_tool
def get_segment_id_by_name_tool(segment_name: str) -> int:
    """Translate a human-readable segment name to its internal numeric ID.

    Args:
        segment_name: The (case-insensitive) name of the segment, e.g.
            "Enterprise Mobility Solutions".
    Returns:
        The integer `id` of the segment inside the *segments* table.
    """

    return get_segment_id_by_name(segment_name)


@_make_tool
def get_financial_metric_value_tool(segment_id: int, year: int, metric: str) -> float:
    """Fetch a numeric **financial metric** for a given segment & year.

    Args:
        segment_id: The primary-key ID of the segment (see
            `get_segment_id_by_name_tool`).
        year: Fiscal year of interest (e.g., 2007).
        metric: Name of the metric – examples include "net_sales",
            "operating_earnings", etc.
    Returns:
        The metric value as a float.  Monetary values are expressed in millions
        of USD where appropriate.
    """

    return get_financial_metric_value(segment_id, year, metric)


@_make_tool
def get_share_snapshot_id_tool(year: int) -> int:
    """Return the snapshot primary-key that stores share-of-sales data.

    Args:
        year: Fiscal year whose snapshot ID is requested.
    Returns:
        The integer ID of the corresponding row in the *share_snapshots* table.
    """

    return get_share_snapshot_id(year)


@_make_tool
def get_segment_share_percent_from_snapshot_tool(snapshot_id: int, segment_id: int) -> float:
    """Retrieve a segment's percentage contribution to consolidated sales.

    Args:
        snapshot_id: ID of the share snapshot (see `get_share_snapshot_id_tool`).
        segment_id: ID of the business segment (see `get_segment_id_by_name_tool`).
    Returns:
        The share percentage (0–100) as a float.
    """

    return get_segment_share_percent_from_snapshot(snapshot_id, segment_id)


@_make_tool
def list_regions_tool() -> List[str]:
    """List every geographical region recorded in the database.

    Args:
        None
    Returns:
        A list of region names (strings) sorted alphabetically.
    """

    return list_regions()


@_make_tool
def get_region_sales_tool(segment_id: int, year: int, region_name: str) -> float:
    """Return net sales for a specific *segment-year-region* tuple.

    Args:
        segment_id: ID of the business segment.
        year: Fiscal year of interest.
        region_name: Human-readable name of the region (case-insensitive),
            e.g., "North America".
    Returns:
        Net sales expressed in millions of USD.
    """

    return get_region_sales(segment_id, year, region_name)


@_make_tool
def compute_consolidated_sales_millions_tool(segment_sales_millions: float, share_percent: float) -> float:
    """Compute consolidated net sales given a segment's sales & share %.

    Args:
        segment_sales_millions: Net sales of the segment (in millions USD).
        share_percent: The percentage that the segment represents of total
            consolidated sales (0–100).
    Returns:
        The implied consolidated net sales for the company (in millions USD).
    """

    return compute_consolidated_sales_millions(segment_sales_millions, share_percent)

# ---------------------------------------------------------------------------
# 4️⃣  Aggregate all tool objects into the list expected by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS: List[Any] = [
    get_all_segment_names_tool,
    get_segment_id_by_name_tool,
    get_financial_metric_value_tool,
    get_share_snapshot_id_tool,
    get_segment_share_percent_from_snapshot_tool,
    list_regions_tool,
    get_region_sales_tool,
    compute_consolidated_sales_millions_tool,
]
