from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose a list named ``TOOLS`` containing *smolagents*-compatible wrappers
around the domain-specific helper functions defined in ``tools_augmented``.
These wrappers are thin shims whose sole purpose is to attach the
``@smolagents.tools.tool`` decorator **and** provide full Google-style
docstrings so that *smolagents* can auto-generate JSON-schemas for tool
calling.

The set (and ordering) of wrapped functions mirrors exactly the public tools
exported by ``tools_augmented.py`` so that any agent built against those APIs
will work unchanged when importing from ``tool_proxy``.
"""

from typing import List, Tuple, Any, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_facility_category_id,
    get_metric_value,
    compute_ratio,
    list_all_categories,
    list_available_metric_names,
    get_approximate_number,
)

###############################################################################
# Wrapper functions (decorated with @_make_tool)
###############################################################################


@_make_tool
def get_facility_category_id_tool(facility_name: str) -> int:  # noqa: D401
    """Return the internal *category_id* for the given facility name.

    Args:
        facility_name: Human-readable facility name (e.g., "warehouses").

    Returns:
        Integer identifier corresponding to the facility category.
    """

    return get_facility_category_id(facility_name)


@_make_tool
def get_metric_value_tool(category_id: int, metric_name: str) -> int:  # noqa: D401
    """Return the metric value for a given facility category.

    Args:
        category_id: Identifier obtained from ``get_facility_category_id_tool``.
        metric_name: Name of the metric to retrieve (e.g.,
            "approximate_size_sqft").

    Returns:
        The requested metric value as an integer.
    """

    return get_metric_value(category_id, metric_name)


@_make_tool
def compute_ratio_tool(numerator: Union[int, float], denominator: Union[int, float]) -> float:  # noqa: D401,E501
    """Compute ``numerator ÷ denominator`` rounded to one decimal place.

    Args:
        numerator: The dividend in the ratio calculation.
        denominator: The divisor in the ratio calculation. **Must not be 0.**

    Returns:
        The ratio rounded to a single decimal place.
    """

    return compute_ratio(numerator, denominator)


@_make_tool
def list_all_categories_tool() -> List[Tuple[int, str]]:  # noqa: D401
    """Return a list of all ``(category_id, category_name)`` tuples.

    Args:
        None

    Returns:
        A list of tuples representing every facility category in the database.
    """

    return list_all_categories()


@_make_tool
def list_available_metric_names_tool() -> List[str]:  # noqa: D401
    """Return a list of distinct metric names present in the database.

    Args:
        None

    Returns:
        Sorted list of metric name strings.
    """

    return list_available_metric_names()


@_make_tool
def get_approximate_number_tool(category_id: int) -> int:  # noqa: D401
    """Return the ``approximate_number`` metric for the specified facility.

    Args:
        category_id: Internal identifier for the facility category.

    Returns:
        The ``approximate_number`` metric as an integer.
    """

    return get_approximate_number(category_id)

###############################################################################
# Public list consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    get_facility_category_id_tool,
    get_metric_value_tool,
    compute_ratio_tool,
    list_all_categories_tool,
    list_available_metric_names_tool,
    get_approximate_number_tool,
]
