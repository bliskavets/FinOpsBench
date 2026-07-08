from __future__ import annotations

"""
Proxy layer that exposes helper functions from *tools_augmented.py* to the
*smolagents* runtime used in *agent_runner.py*.

Each helper is wrapped with the `@_make_tool` decorator so that the agent can
invoke it via function-calling.  The public symbol exported by this module is
`TOOLS`: a plain Python list containing every wrapped tool function in the
order that we want to expose them.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying domain-specific helper functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_items_by_keyword,
    get_item_id,
    get_year_id,
    get_metric_value,
    compute_percentage_change,
    list_business_units,
    get_unit_metric,
)

###############################################################################
#                           Core tool wrappers                               #
###############################################################################


@_make_tool
def search_items_by_keyword_tool(keyword: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Search the `items` catalog for names that contain *keyword* (case-insensitive).

    Args:
        keyword: Substring to look for inside each item name.

    Returns:
        A list – possibly empty – of tuples *(item_id, item_name)* ordered
        alphabetically by name.
    """

    return search_items_by_keyword(keyword)


@_make_tool
def get_item_id_tool(item_name: str) -> Optional[int]:
    """Resolve an exact *item_name* to its internal identifier.

    Args:
        item_name: The full textual description that must match exactly (case
            insensitive) in the database.

    Returns:
        The corresponding *item_id* if the name exists, otherwise **None**.
    """

    return get_item_id(item_name)


@_make_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Translate a calendar year (e.g., 2012) to the DB's `year_id`.

    Args:
        year: Four-digit calendar year.

    Returns:
        The internal identifier for that year, or **None** if the year is not
        present in the database.
    """

    return get_year_id(year)


@_make_tool
def get_metric_value_tool(item_id: int, year_id: int) -> Optional[float]:
    """Fetch the numerical value for a given `(item_id, year_id)` pair.

    Args:
        item_id: Primary-key value from the `items` table.
        year_id: Primary-key value from the `fiscal_years` table.

    Returns:
        The stored metric value, or **None** if the combination is missing.
    """

    return get_metric_value(item_id, year_id)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value*.

    The formula applied is::

        ((new_value - old_value) / old_value) * 100

    Args:
        old_value: Starting value – must be non-zero because it is used as the
            denominator in the percentage calculation.
        new_value: Ending value whose change relative to *old_value* will be
            expressed as a percentage.

    Returns:
        The computed percentage change.  A positive number indicates an
        increase, a negative number a decrease.
    """

    return compute_percentage_change(old_value, new_value)

###############################################################################
#               Supplementary / distraction tool wrappers                    #
###############################################################################


@_make_tool
def list_business_units_tool() -> List[str]:
    """Return the list of all business-unit names in the database.

    Args:
        None

    Returns:
        A list of strings such as ``["APAC", "EMEA", ...]``.
    """

    return list_business_units()


@_make_tool
def get_unit_metric_tool(unit_name: str, item_keyword: str, year: int) -> Optional[float]:
    """Retrieve a metric tied to a specific business unit after fuzzy item search.

    Args:
        unit_name: Exact name of the business unit (e.g., ``"APAC"``).
        item_keyword: Substring used to locate the desired item.
        year: Calendar year whose metric value is requested.

    Returns:
        The metric value if found, otherwise **None**.
    """

    return get_unit_metric(unit_name, item_keyword, year)


###############################################################################
# Public registry consumed by *agent_runner.py*                              #
###############################################################################

TOOLS = [
    search_items_by_keyword_tool,
    get_item_id_tool,
    get_year_id_tool,
    get_metric_value_tool,
    compute_percentage_change_tool,
    list_business_units_tool,
    get_unit_metric_tool,
]
