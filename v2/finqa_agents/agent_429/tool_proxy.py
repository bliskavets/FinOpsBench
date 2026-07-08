from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *augmented* finance-domain helpers found in ``tools_augmented.py``
through HuggingFace *smolagents* @_make_tool wrappers so that
``agent_runner.py`` can import a single ``TOOLS`` list and run the agent with
full tool-calling capabilities.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_entities,
    get_entity_id,
    get_entity_category,
    list_years,
    get_year_id,
    get_return_series_value,
    compute_percentage_change,
    get_noise_metric,
)

###############################################################################
# Wrapper functions – each helper gets a thin @_make_tool façade so that
# *smolagents* can auto-generate the JSON schema for tool invocation.
###############################################################################


@_make_tool
def list_entities_tool() -> List[str]:
    """Return the names of all entities stored in the finance database.

    Returns:
        List[str]: Alphabetically-sorted list of entity names.
    """
    return list_entities()


@_make_tool
def get_entity_id_tool(entity_name: str) -> Optional[int]:
    """Translate a human-readable entity name into its primary-key integer.

    Args:
        entity_name: Exact name of the entity (e.g. "peer group").

    Returns:
        Optional[int]: Internal ID if the entity exists, else *None*.
    """
    return get_entity_id(entity_name)


@_make_tool
def get_entity_category_tool(entity_name: str) -> Optional[str]:
    """Fetch the category string (e.g. "index", "company") for an entity.

    Args:
        entity_name: Human entity name.

    Returns:
        Optional[str]: Category if available, otherwise *None*.
    """
    return get_entity_category(entity_name)


@_make_tool
def list_years_tool() -> List[int]:
    """Return every calendar year represented in the database.

    Returns:
        List[int]: Sorted list of years (integers).
    """
    return list_years()


@_make_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Convert a calendar year into its surrogate primary-key ID.

    Args:
        year: Calendar year (e.g. ``2011``).

    Returns:
        Optional[int]: Internal ID if the year exists, else *None*.
    """
    return get_year_id(year)


@_make_tool
def get_return_series_value_tool(entity_id: int, year_id: int, series_type: str) -> Optional[float]:
    """Retrieve a numeric datapoint from the *return_series* table.

    Args:
        entity_id: Primary-key ID for the entity.
        year_id: Primary-key ID for the calendar year.
        series_type: Series type to fetch (e.g. "cumulative", "price").

    Returns:
        Optional[float]: Numerical value if present, else *None*.
    """
    return get_return_series_value(entity_id, year_id, series_type)


@_make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage change from *start_value* to *end_value*.

    Args:
        start_value: Baseline value.
        end_value: Comparison value.

    Returns:
        float: Percentage change rounded to one decimal place.
    """
    return compute_percentage_change(start_value, end_value)


@_make_tool
def get_noise_metric_tool(entity_id: int, metric_name: str) -> Optional[float]:
    """Return an arbitrary financial metric (not required for core task).

    Args:
        entity_id: Primary-key ID of the entity.
        metric_name: Name of the metric (e.g. "ebit_margin").

    Returns:
        Optional[float]: Metric value or *None*.
    """
    return get_noise_metric(entity_id, metric_name)


###############################################################################
# Public export – the list that ``agent_runner.py`` expects to import.
###############################################################################

TOOLS = [
    list_entities_tool,
    get_entity_id_tool,
    get_entity_category_tool,
    list_years_tool,
    get_year_id_tool,
    get_return_series_value_tool,
    compute_percentage_change_tool,
    get_noise_metric_tool,  # included for completeness; agent may ignore it
]
