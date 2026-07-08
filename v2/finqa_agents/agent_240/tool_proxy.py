from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Wrap every public helper from ``tools_augmented.py`` with the
``@smolagents.tools.tool`` decorator so they can be consumed by
`agent_runner.py`.  The decorated callables are gathered into the **TOOLS**
list that the runner imports.

NOTE – *smolagents* is very strict about docstring format: every parameter of
any wrapped function **must** be mentioned under an ``Args:`` block.  This
file therefore provides explicit, Google-style docstrings for **all** tools.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_properties,
    get_property_id_by_name,
    get_property_category,
    list_industrial_property_ids,
    get_average_rent_psf,
    get_rent_series,
    get_occupancy_rate,
)

###############################################################################
# Wrapper functions (decorated)                                               #
###############################################################################


@_make_tool
def list_all_properties_tool() -> List[str]:
    """Return the names of **all** properties stored in the database.

    Args:
        None
    Returns:
        List[str]: A lexicographically-sorted list containing every property
        name present in the dataset.
    """
    return list_all_properties()


@_make_tool
def get_property_id_by_name_tool(name: str) -> int:
    """Translate a property *name* to its internal numeric identifier.

    Args:
        name (str): Exact, **case-sensitive** name of the property as stored in
            the database.
    Returns:
        int: The corresponding ``property_id``.
    """
    return get_property_id_by_name(name)


@_make_tool
def get_property_category_tool(property_id: int) -> str:
    """Return the *category* (industrial / office / …) of a property.

    Args:
        property_id (int): Internal identifier obtained from
            ``get_property_id_by_name_tool`` or similar.
    Returns:
        str: The category string for the property.
    """
    return get_property_category(property_id)


@_make_tool
def list_industrial_property_ids_tool() -> List[int]:
    """List the IDs of every property whose category is **industrial**.

    Args:
        None
    Returns:
        List[int]: A list of integer ``property_id`` values.
    """
    return list_industrial_property_ids()


@_make_tool
def get_average_rent_psf_tool(property_id: int, year: int) -> float:
    """Average annual rent per square foot for a given property & year.

    Args:
        property_id (int): Internal identifier of the property.
        year (int): Four-digit calendar year (e.g. ``2005``).
    Returns:
        float: Average rent expressed in USD per square foot.
    """
    return get_average_rent_psf(property_id, year)


@_make_tool
def get_rent_series_tool(property_id: int, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping ``year → rent`` for a closed interval of years.

    Args:
        property_id (int): Internal identifier of the property.
        start_year (int): First year in the interval **(inclusive)**.
        end_year (int): Last year in the interval **(inclusive)**.
    Returns:
        Dict[int, float]: Dictionary where keys are years and values are rents
        (USD/ft²).
    """
    return get_rent_series(property_id, start_year, end_year)


@_make_tool
def get_occupancy_rate_tool(property_id: int, year: int) -> float:
    """Return the occupancy percentage for the specified (property, year).

    Args:
        property_id (int): Internal identifier of the property.
        year (int): Calendar year of interest.
    Returns:
        float: Occupancy rate expressed as a percentage (e.g. ``96.9`` means
        96.9%).
    """
    return get_occupancy_rate(property_id, year)

###############################################################################
# List exposed to agent_runner.py                                             #
###############################################################################

TOOLS = [
    list_all_properties_tool,
    get_property_id_by_name_tool,
    get_property_category_tool,
    list_industrial_property_ids_tool,
    get_average_rent_psf_tool,
    get_rent_series_tool,
    get_occupancy_rate_tool,
]
