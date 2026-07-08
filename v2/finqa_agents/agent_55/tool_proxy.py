from __future__ import annotations

"""tool_proxy.py
=================
This module exposes the domain-specific tools (wrapped with the
``@smolagents.tools.tool`` decorator) so that *agent_runner.py* can import a
single ``TOOLS`` list and pass it straight to a ``ToolCallingAgent``.

The wrappers below are VERY thin: they simply forward the call to the
real implementation found in *tools_augmented.py* while providing a
parsable docstring ("Args:" / "Returns:") required by **smolagents** for
JSON-schema generation.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_entity_id,
    get_cumulative_return_by_id,
    compute_difference,
    format_as_percentage,
    list_entities_by_category,
    get_entity_category,
    get_sector_description,
)

###############################################################################
# Core tools (needed to answer the question)                                  #
###############################################################################


@_make_tool
def lookup_entity_id_tool(entity_name: str) -> int:  # noqa: D401
    """Return the internal identifier (*id*) for an entity.

    Args:
        entity_name: Company or index name (case-insensitive).

    Returns:
        Integer primary-key stored in ``entities.id``.
    """

    return lookup_entity_id(entity_name)


@_make_tool
def get_cumulative_return_by_id_tool(entity_id: int, as_of_date: str) -> float:  # noqa: D401
    """Fetch the cumulative total-return index of an entity for a given date.

    Args:
        entity_id: Primary-key of the entity (see ``lookup_entity_id_tool``).
        as_of_date: Date in the form ``YYYY-MM-DD`` (e.g. ``"2007-12-31"``).

    Returns:
        The cumulative return value recorded in the database.
    """

    return get_cumulative_return_by_id(entity_id, as_of_date)


@_make_tool
def compute_difference_tool(value_1: float, value_2: float) -> float:  # noqa: D401
    """Compute *value_1 – value_2* rounded to two decimal places.

    Args:
        value_1: Minuend.
        value_2: Subtrahend.

    Returns:
        Difference rounded to two decimals.
    """

    return compute_difference(value_1, value_2)


@_make_tool
def format_as_percentage_tool(number: float) -> str:  # noqa: D401
    """Format *number* as a percentage string with two-decimal precision.

    Args:
        number: Numeric value to format.

    Returns:
        String such as ``"-12.34%"`` retaining the sign of *number*.
    """

    return format_as_percentage(number)


###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def list_entities_by_category_tool(category: str) -> List[str]:  # noqa: D401
    """List the entity names belonging to a given category.

    Args:
        category: Either ``"Company"`` or ``"Index"``.

    Returns:
        List of entity names ordered alphabetically.
    """

    return list_entities_by_category(category)


@_make_tool
def get_entity_category_tool(entity_name: str) -> str:  # noqa: D401
    """Return whether an entity is a *Company* or an *Index*.

    Args:
        entity_name: Name whose category is requested.

    Returns:
        The string ``"Company"`` or ``"Index"``.
    """

    return get_entity_category(entity_name)


@_make_tool
def get_sector_description_tool(entity_name: str) -> str:  # noqa: D401
    """Get the human-readable sector description for an entity.

    Args:
        entity_name: Name of the entity.

    Returns:
        A textual sector description (mostly irrelevant to the core task).
    """

    return get_sector_description(entity_name)


###############################################################################
# Public interface – list of tool callables to be imported by agent_runner.py #
###############################################################################

TOOLS = [
    lookup_entity_id_tool,
    get_cumulative_return_by_id_tool,
    compute_difference_tool,
    format_as_percentage_tool,
    # — supplementary tools
    list_entities_by_category_tool,
    get_entity_category_tool,
    get_sector_description_tool,
]
