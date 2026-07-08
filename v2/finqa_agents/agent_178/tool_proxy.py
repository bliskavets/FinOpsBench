from __future__ import annotations

"""tool_proxy.py
=================
Expose the primitives defined in *tools_augmented.py* as smolagents-compatible
"tools" so that they can be consumed by the generic ``agent_runner.py`` script.

Each wrapper is decorated with ``@_make_tool`` (re-exported from
``smolagents.tools.tool``) so that smolagents can automatically synthesise the
JSON schema required for tool-calling chat models.

The wrappers do **no additional work** – they simply delegate the call to the
underlying helper and relay the return value.  Comprehensive docstrings are
included because smolagents relies on them to build the schema.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_entity_id,
    get_date_id,
    get_cumulative_return_value_by_ids,
    percentage_change,
    list_all_entities,
    get_sector,
)

###############################################################################
# Core task-relevant tools
###############################################################################


@_make_tool
def get_entity_id_tool(entity_name: str) -> int:  # noqa: D401
    """Return the internal integer identifier for *entity_name*.

    Args:
        entity_name: Human-readable company / index name (case-insensitive).

    Returns:
        The `id` used inside the SQLite database to represent *entity_name*.
    """

    return get_entity_id(entity_name)


@_make_tool
def get_date_id_tool(date_string: str) -> int:  # noqa: D401
    """Return the internal integer identifier for *date_string*.

    Args:
        date_string: Reporting date formatted as ``MM/DD/YYYY`` (e.g. "12/31/2015").

    Returns:
        The database `id` associated with *date_string*.
    """

    return get_date_id(date_string)


@_make_tool
def get_cumulative_return_value_by_ids_tool(entity_id: int, date_id: int) -> float:  # noqa: D401
    """Return the cumulative-return *value* for the (entity_id, date_id) pair.

    Args:
        entity_id: Identifier obtained via :pyfunc:`get_entity_id_tool`.
        date_id:   Identifier obtained via :pyfunc:`get_date_id_tool`.

    Returns:
        The cumulative-return index (i.e. value of a hypothetical $100 investment).
    """

    return get_cumulative_return_value_by_ids(entity_id, date_id)


@_make_tool
def percentage_change_tool(start_value: float, end_value: float, precision: int = 2) -> str:  # noqa: D401
    """Compute the percentage change between *start_value* and *end_value*.

    Args:
        start_value: Numeric value at the start of the period.
        end_value:   Numeric value at the end of the period.
        precision:   Number of decimal places to include in the formatted result.

    Returns:
        A string such as ``"60.61%"`` with the requested precision.
    """

    return percentage_change(start_value, end_value, precision)

###############################################################################
# Supplementary / distracting tools – not required for the optimal solution
###############################################################################


@_make_tool
def list_all_entities_tool() -> List[str]:  # noqa: D401
    """Return an alphabetically-sorted list of every entity stored in the DB.

    Returns:
        List of canonical entity names.
    """

    return list_all_entities()


@_make_tool
def get_sector_tool(entity_name: str) -> str:  # noqa: D401
    """Return the *sector* label associated with *entity_name* (if any).

    Args:
        entity_name: Company or index name.

    Returns:
        Sector label (e.g. ``"Industrials"``) or ``"Unknown"``.
    """

    return get_sector(entity_name)

###############################################################################
# Public registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    get_entity_id_tool,
    get_date_id_tool,
    get_cumulative_return_value_by_ids_tool,
    percentage_change_tool,
    list_all_entities_tool,
    get_sector_tool,
]
