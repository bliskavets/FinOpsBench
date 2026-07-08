from __future__ import annotations

"""Tool-proxy layer exposing the domain helpers in *tools_augmented.py* to
an LLM via the *smolagents* @_make_tool decorator.

The script is intentionally lightweight: it only wraps every public function
from *tools_augmented.py* so that *agent_runner.py* can import a single
`TOOLS` list and pass it straight to the `ToolCallingAgent` constructor.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw helper functions from the augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_plans,
    get_plan_id,
    list_asset_classes,
    get_asset_class_id,
    get_allocation_percent,
    calculate_percent_change,
    get_market_index_level,  # noise / optional
)

# ---------------------------------------------------------------------------
# Wrapper functions – one per helper.  They merely forward the call but expose
# Google-style docstrings so that the *smolagents* docstring parser is happy.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_plans_tool() -> List[str]:
    """Return the names of all pension / benefit plans stored in the database.

    Returns:
        A list of plan names sorted alphabetically.
    """

    return list_available_plans()


@_make_tool
def get_plan_id_tool(plan_name: str) -> int:
    """Translate a human-readable plan name to its numeric identifier.

    Args:
        plan_name: Exact plan name (case-insensitive) as returned by
            `list_available_plans_tool`.

    Returns:
        The internal ID of the requested plan.
    """

    return get_plan_id(plan_name)


@_make_tool
def list_asset_classes_tool(category: Optional[str] = None) -> List[str]:
    """List asset-class names available in the database.

    Args:
        category: Optional category filter such as ``"equity"`` or ``"debt"``.
            When *None* (default) no filtering is applied.

    Returns:
        Alphabetically-sorted list of asset-class names.
    """

    return list_asset_classes(category)


@_make_tool
def get_asset_class_id_tool(asset_name: str) -> int:
    """Convert an asset-class name to its numeric identifier.

    Args:
        asset_name: Exact asset-class name (case-insensitive) as returned by
            `list_asset_classes_tool`.

    Returns:
        Numeric ID of the asset class.
    """

    return get_asset_class_id(asset_name)


@_make_tool
def get_allocation_percent_tool(plan_id: int, year: int, asset_class_id: int) -> float:
    """Retrieve the allocation percentage for a given plan / year / asset class.

    Args:
        plan_id: Numeric identifier of the pension / benefit plan.
        year: Fiscal year of interest (e.g. ``2018``).
        asset_class_id: Numeric identifier of the asset class.

    Returns:
        Allocation expressed in percent (e.g. ``49.0``).
    """

    return get_allocation_percent(plan_id, year, asset_class_id)


@_make_tool
def calculate_percent_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        new_value: The newer (more recent) value.
        old_value: The older (baseline) value.

    Returns:
        Percentage change calculated as ``(new − old) / old * 100``.
    """

    return calculate_percent_change(new_value, old_value)


# ---------------------------------------------------------------------------
# Decoy / distraction tool – exposed for completeness
# ---------------------------------------------------------------------------


@_make_tool
def get_market_index_level_tool(index_symbol: str, record_date: str) -> Optional[float]:
    """Return the closing level for a market index on a specific date.

    This tool is *not* required for the core pension-plan question; it merely
    adds noise so that agents must pick the relevant tools themselves.

    Args:
        index_symbol: Index ticker (e.g. ``"SPX"``).
        record_date: ISO date string ``YYYY-MM-DD``.

    Returns:
        Closing level if the record exists, else ``None``.
    """

    return get_market_index_level(index_symbol, record_date)


# ---------------------------------------------------------------------------
# Public export consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_plans_tool,
    get_plan_id_tool,
    list_asset_classes_tool,
    get_asset_class_id_tool,
    get_allocation_percent_tool,
    calculate_percent_change_tool,
    get_market_index_level_tool,  # decoy
]
