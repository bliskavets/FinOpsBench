from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers implemented in *tools_augmented.py* as *smolagents* tools.
The only difference versus calling those helpers directly is that we attach
The `@_make_tool` decorator from *smolagents* so that they can be invoked
via the structured-tool-calling interface expected by `agent_runner.py`.

All docstrings follow the Google style that *smolagents* can parse; every
argument is explicitly documented so that JSON-schema generation succeeds.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helper functions that actually perform the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_entity_id,
    get_year_id,
    get_cumulative_return,
    compute_percentage_ratio,
    search_entities,
    list_entities_by_sector,
    get_sectors_for_entity,
    get_average_return_for_entity,
)

###############################################################################
#                       Thin, well-documented wrappers                       #
###############################################################################


@_make_tool
def find_entity_id_tool(entity_name: str) -> int:
    """Return the internal identifier for *entity_name*.

    Args:
        entity_name (str): The *exact* official name of the entity. The match
            is case-insensitive but must otherwise be exact (e.g.
            "state street corporation").

    Returns:
        int: Primary-key identifier of the entity inside the database.
    """

    return find_entity_id(entity_name)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Convert a calendar year to its internal identifier.

    Args:
        year (int): Four-digit calendar year (e.g. ``2012``).

    Returns:
        int: Primary-key identifier of the year in the database.
    """

    return get_year_id(year)


@_make_tool
def get_cumulative_return_tool(entity_id: int, year_id: int) -> float:
    """Fetch the cumulative total shareholder return (TSR).

    Args:
        entity_id (int): Internal identifier of the entity whose return we
            want to obtain.
        year_id (int): Internal identifier of the calendar year.

    Returns:
        float: Cumulative TSR value stored in the database.
    """

    return get_cumulative_return(entity_id, year_id)


@_make_tool
def compute_percentage_ratio_tool(part_value: float, base_value: float) -> str:
    """Return ``(part_value / base_value * 100)``, rounded, suffixed with "%".

    Args:
        part_value (float): Numerator in the percentage calculation.
        base_value (float): Denominator in the percentage calculation.

    Returns:
        str: Percentage rounded to the nearest whole number and suffixed with
            a percent sign, e.g. ``"56%"``.
    """

    return compute_percentage_ratio(part_value, base_value)


###############################################################################
#                    Auxiliary / distraction wrappers                        #
###############################################################################


@_make_tool
def search_entities_tool(name_fragment: str) -> List[Dict[str, Any]]:
    """Search entities whose names contain *name_fragment*.

    Args:
        name_fragment (str): Sub-string to search for (case-insensitive).

    Returns:
        list[dict]: A list of dictionaries with keys ``id`` and ``name`` sorted
            alphabetically by name.
    """

    return search_entities(name_fragment)


@_make_tool
def list_entities_by_sector_tool(sector_name: str) -> List[str]:
    """List entity names associated with *sector_name*.

    Args:
        sector_name (str): Sector name such as ``"financials"``.

    Returns:
        list[str]: Entity names that belong to the specified sector.
    """

    return list_entities_by_sector(sector_name)


@_make_tool
def get_sectors_for_entity_tool(entity_id: int) -> List[str]:
    """Return sector names linked to *entity_id*.

    Args:
        entity_id (int): Internal identifier of the entity.

    Returns:
        list[str]: Sector names for the entity, ordered alphabetically.
    """

    return get_sectors_for_entity(entity_id)


@_make_tool
def get_average_return_for_entity_tool(entity_id: int) -> float:
    """Compute the average TSR across *all* years for *entity_id*.

    Args:
        entity_id (int): Internal identifier of the entity.

    Returns:
        float: Arithmetic mean of cumulative TSR values for the entity.
    """

    return get_average_return_for_entity(entity_id)

###############################################################################
#                           Public export list                               #
###############################################################################

TOOLS = [
    # Essential tools for the optimal reasoning path
    find_entity_id_tool,
    get_year_id_tool,
    get_cumulative_return_tool,
    compute_percentage_ratio_tool,
    # Auxiliary / decoy tools
    search_entities_tool,
    list_entities_by_sector_tool,
    get_sectors_for_entity_tool,
    get_average_return_for_entity_tool,
]
