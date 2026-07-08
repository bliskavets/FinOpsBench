from __future__ import annotations

"""tool_proxy.py

Expose the high-level helper functions in *tools_augmented.py* as smolagents
Tools so that **agent_runner.py** can import and use them.

Every wrapper does three things:
1.  Ensure the synthetic SQLite database exists (building it on-the-fly if
    required).
2.  Delegate the call to the real helper located in *tools_augmented.py*.
3.  Return the helper’s result unchanged.

Each wrapper **must** have a complete Google-style docstring with *Args* / *Returns*
sections so that *smolagents* can auto-generate a JSON schema for the tool.
"""

from pathlib import Path
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – should be present in the eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (actual business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    search_segments_by_name,
    list_metrics_for_segment,
    get_metric_value,
    list_available_top_n_values,
    get_top_customers_share_percent,
    compute_sales_amount,
    get_customer_group_sales,  # distraction helper – not essential
)

# We can rebuild the DB if needed
try:
    from synthetic_db_generator_augmented import build_augmented_database  # type: ignore
except ImportError:  # pragma: no cover – generator expected to exist
    build_augmented_database = None  # type: ignore

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – ensure DB exists before any tool call
# ---------------------------------------------------------------------------

def _ensure_database_ready() -> None:
    """Create the augmented SQLite DB if it does not yet exist."""
    if Path(DB_PATH).exists():
        return

    if build_augmented_database is not None:
        build_augmented_database(DB_PATH)


###############################################################################
# Wrappers registered as smolagents Tools                                     #
###############################################################################


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the technical IDs of all business segments in the database.

    Args:
    Returns:
        list[str]: Every *segment_id* sorted alphabetically.
    """
    _ensure_database_ready()
    return list_business_segments()


@_make_tool
def search_segments_by_name_tool(keyword: str) -> List[Tuple[str, str]]:
    """Search for segments whose display name contains a given keyword.

    Args:
        keyword (str): Word or phrase to search for (case-insensitive).

    Returns:
        list[tuple[str, str]]: Tuples of *(segment_id, display_name)* that match.
    """
    _ensure_database_ready()
    return search_segments_by_name(keyword)


@_make_tool
def list_metrics_for_segment_tool(segment_id: str, year: int) -> List[str]:
    """List every financial metric available for a segment in a year.

    Args:
        segment_id (str): Canonical identifier for the business segment.
        year (int): Fiscal year of interest (e.g., 2008).

    Returns:
        list[str]: Metric codes such as "NET_SALES", "CAPEX", etc.
    """
    _ensure_database_ready()
    return list_metrics_for_segment(segment_id, year)


@_make_tool
def get_metric_value_tool(segment_id: str, year: int, metric_code: str) -> float:
    """Retrieve the numeric value (in millions USD) of a financial metric.

    Args:
        segment_id (str): Business segment identifier.
        year (int): Fiscal year (e.g., 2008).
        metric_code (str): Metric code (e.g., "NET_SALES").

    Returns:
        float: Metric value in millions of dollars.
    """
    _ensure_database_ready()
    return get_metric_value(segment_id, year, metric_code)


@_make_tool
def list_available_top_n_values_tool(segment_id: str, year: int) -> List[int]:
    """Show which *N* values are available for top-customer share percentages.

    Args:
        segment_id (str): Business segment identifier.
        year (int): Fiscal year.

    Returns:
        list[int]: Values of *N* such as 3, 5, 10.
    """
    _ensure_database_ready()
    return list_available_top_n_values(segment_id, year)


@_make_tool
def get_top_customers_share_percent_tool(segment_id: str, year: int, top_n: int) -> float:
    """Percentage of sales attributable to the segment’s top-*N* customers.

    Args:
        segment_id (str): Business segment identifier.
        year (int): Fiscal year.
        top_n (int): Number of top customers (e.g., 5).

    Returns:
        float: Share percentage in the range 0-100.
    """
    _ensure_database_ready()
    return get_top_customers_share_percent(segment_id, year, top_n)


@_make_tool
def compute_sales_amount_tool(net_sales_millions: Union[int, float], share_percent: float) -> int:
    """Multiply *net_sales_millions* by *share_percent* and round the result.

    Args:
        net_sales_millions (float | int): Net sales in millions of USD.
        share_percent (float): Percentage share (0-100).

    Returns:
        int: Dollar amount (in millions) rounded to the nearest whole number.
    """
    # DB not strictly required, but for symmetry we still ensure it exists.
    _ensure_database_ready()
    return compute_sales_amount(net_sales_millions, share_percent)


###############################################################################
# Supplementary / distraction tool                                           #
###############################################################################


@_make_tool
def get_customer_group_sales_tool(segment_id: str, year: int, group_id: str) -> float:
    """Return absolute sales for a named customer group (decoy helper).

    Args:
        segment_id (str): Business segment identifier.
        year (int): Fiscal year.
        group_id (str): Customer-group code (e.g., "DISTRIBUTORS").

    Returns:
        float: Sales in millions of dollars.
    """
    _ensure_database_ready()
    return get_customer_group_sales(segment_id, year, group_id)


# ---------------------------------------------------------------------------
# List of tool objects imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_business_segments_tool,
    search_segments_by_name_tool,
    list_metrics_for_segment_tool,
    get_metric_value_tool,
    list_available_top_n_values_tool,
    get_top_customers_share_percent_tool,
    compute_sales_amount_tool,
    get_customer_group_sales_tool,  # decoy – keeps the toolset realistic
]
