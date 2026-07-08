from __future__ import annotations

"""tool_proxy.py – thin wrappers that expose our augmented finance helpers
through HuggingFace *smolagents* so that `agent_runner.py` can import a ready
``TOOLS`` list.

Each wrapper is decorated with ``@_make_tool`` to build the JSON schema that
*smolagents* requires when deciding which tool to call.  The wrappers forward
all arguments verbatim to the real implementation living in ``tools_augmented``.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-exported helpers from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    get_entity_id,
    list_all_dates,
    get_date_id,
    get_cumulative_return_by_ids,
    get_cumulative_return,
    subtract,
    format_as_percentage,
    get_index_metadata,
    list_entities_by_region,
)

###############################################################################
# Wrapper functions – one per underlying helper                               #
###############################################################################

@_make_tool
def list_all_entities_tool() -> List[str]:  # type: ignore[valid-type]
    """Return every entity name available in the dataset.

    Returns:
        List[str]: Alphabetically-sorted entity names such as
            "cadence design systems inc.".
    """
    return list_all_entities()


@_make_tool
def get_entity_id_tool(entity_name: str) -> int:  # type: ignore[valid-type]
    """Translate a textual entity name into its numeric identifier.

    Args:
        entity_name (str): Exact entity name as returned by
            ``list_all_entities_tool`` (case-sensitive).

    Returns:
        int: Internal numeric identifier for the entity.
    """
    return get_entity_id(entity_name)


@_make_tool
def list_all_dates_tool() -> List[str]:  # type: ignore[valid-type]
    """Return every date stored in the database.

    Returns:
        List[str]: Date strings such as "12/29/07" sorted chronologically.
    """
    return list_all_dates()


@_make_tool
def get_date_id_tool(date_str: str) -> int:  # type: ignore[valid-type]
    """Translate a date string into its numeric identifier.

    Args:
        date_str (str): Exact date string as found in ``list_all_dates_tool``.

    Returns:
        int: Internal numeric identifier for the date.
    """
    return get_date_id(date_str)


@_make_tool
def get_cumulative_return_by_ids_tool(entity_id: int, date_id: int) -> float:  # type: ignore[valid-type]
    """Fetch the cumulative total-shareholder-return index.

    Args:
        entity_id (int): Numeric entity identifier obtained via
            ``get_entity_id_tool``.
        date_id (int): Numeric date identifier obtained via
            ``get_date_id_tool``.

    Returns:
        float: Cumulative return index value.
    """
    return get_cumulative_return_by_ids(entity_id, date_id)


@_make_tool
def get_cumulative_return_tool(entity_name: str, date_str: str) -> float:  # type: ignore[valid-type]
    """Convenience shortcut that combines ID resolution and data fetch.

    Args:
        entity_name (str): Exact entity name.
        date_str (str): Date string (e.g., "12/29/07").

    Returns:
        float: Cumulative return index value.
    """
    return get_cumulative_return(entity_name, date_str)


@_make_tool
def subtract_tool(value_a: float, value_b: float) -> float:  # type: ignore[valid-type]
    """Return ``value_a - value_b`` (simple arithmetic helper).

    Args:
        value_a (float): Minuend.
        value_b (float): Subtrahend.

    Returns:
        float: Difference of the two numbers.
    """
    return subtract(value_a, value_b)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 2) -> str:  # type: ignore[valid-type]
    """Format a numeric value as a percentage string.

    Args:
        value (float): Value to format.
        decimals (int, optional): Number of decimal places. Defaults to 2.

    Returns:
        str: Formatted percentage, e.g. "-43.05%".
    """
    return format_as_percentage(value, decimals)


# ---------------------------- Distractor helpers --------------------------- #

@_make_tool
def get_index_metadata_tool(entity_name: str) -> Dict[str, str]:  # type: ignore[valid-type]
    """Fetch descriptive metadata for an entity (not needed for main task).

    Args:
        entity_name (str): Exact entity name.

    Returns:
        Dict[str, str]: Metadata fields like inception year, region, etc.
    """
    return get_index_metadata(entity_name)


@_make_tool
def list_entities_by_region_tool(region: str) -> List[str]:  # type: ignore[valid-type]
    """List entities that belong to a specific geographic region.

    Args:
        region (str): Region label stored in metadata (e.g., "North America").

    Returns:
        List[str]: Entity names operating in the selected region.
    """
    return list_entities_by_region(region)


###############################################################################
# Public export expected by `agent_runner.py`                                 #
###############################################################################

TOOLS = [
    list_all_entities_tool,
    get_entity_id_tool,
    list_all_dates_tool,
    get_date_id_tool,
    get_cumulative_return_by_ids_tool,
    get_cumulative_return_tool,
    subtract_tool,
    format_as_percentage_tool,
    get_index_metadata_tool,
    list_entities_by_region_tool,
]
