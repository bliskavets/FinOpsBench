from __future__ import annotations

"""tool_proxy.py – exposes the same public API as tools_augmented.py but
wrapped with the `@tool` decorator from *smolagents* so that
`agent_runner.py` can simply import `TOOLS` and pass them straight to a
`ToolCallingAgent`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Import the *underlying* business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_asset_class_id,
    get_plan_type_id,
    get_plan_year_id,
    get_permitted_range,
    calculate_percentage_difference,
    list_available_asset_classes,
    get_average_min_percent_for_category,
)

# ---------------------------------------------------------------------------
#  Thin wrappers – one per function that should be available to the agent
# ---------------------------------------------------------------------------

@_make_tool
def get_asset_class_id_tool(asset_class_name: str) -> int:  # noqa: D401,E501
    """Return the internal *id* for a given asset-class name.

    Args:
        asset_class_name: Human-readable name of the asset class
                           (e.g. "U.S. Equities").
    Returns:
        Integer primary-key identifier.
    """
    return get_asset_class_id(asset_class_name)


@_make_tool
def get_plan_type_id_tool(plan_type_name: str) -> int:
    """Return the internal *id* for a pension plan type.

    Args:
        plan_type_name: Name of the plan type such as "Master Trust".
    Returns:
        Integer primary-key identifier.
    """
    return get_plan_type_id(plan_type_name)


@_make_tool
def get_plan_year_id_tool(plan_type_id: int, fiscal_year: int) -> int:
    """Return the internal *id* representing a (plan_type, fiscal_year) tuple.

    Args:
        plan_type_id: ID obtained via ``get_plan_type_id_tool``.
        fiscal_year:  Four-digit fiscal year (e.g. 2018).
    Returns:
        Integer primary-key identifier for that row in *plan_years*.
    """
    return get_plan_year_id(plan_type_id, fiscal_year)


@_make_tool
def get_permitted_range_tool(asset_class_id: int, plan_year_id: int) -> Tuple[int, int]:
    """Return the permitted (min%, max%) range for an asset class and year.

    Args:
        asset_class_id: ID from ``get_asset_class_id_tool``.
        plan_year_id:   ID from ``get_plan_year_id_tool``.
    Returns:
        A tuple ``(min_percent, max_percent)``.
    """
    return get_permitted_range(asset_class_id, plan_year_id)


@_make_tool
def calculate_percentage_difference_tool(min_percent: int, max_percent: int) -> int:
    """Return ``max_percent – min_percent`` (percentage-point spread).

    Args:
        min_percent: Lower bound of the range.
        max_percent: Upper bound of the range.
    Returns:
        Difference expressed in percentage points.
    """
    return calculate_percentage_difference(min_percent, max_percent)


# ---------------------------------------------------------------------------
#  Supplementary / distraction tools – exported for completeness
# ---------------------------------------------------------------------------

@_make_tool
def list_available_asset_classes_tool() -> List[str]:
    """Return an alphabetically-sorted list of all asset-class names."""
    return list_available_asset_classes()


@_make_tool
def get_average_min_percent_for_category_tool(category: str, fiscal_year: int) -> float:
    """Return the average of *min_percent* for a category in a given year.

    Args:
        category:     Asset-class category, e.g. "Debt" or "Alternatives".
        fiscal_year:  Four-digit fiscal year (e.g. 2018).
    Returns:
        Average minimum percentage as a float.
    """
    return get_average_min_percent_for_category(category, fiscal_year)


# ---------------------------------------------------------------------------
#  List of Tool objects that agent_runner.py expects to import
# ---------------------------------------------------------------------------

TOOLS = [
    get_asset_class_id_tool,
    get_plan_type_id_tool,
    get_plan_year_id_tool,
    get_permitted_range_tool,
    calculate_percentage_difference_tool,
    list_available_asset_classes_tool,
    get_average_min_percent_for_category_tool,
]
