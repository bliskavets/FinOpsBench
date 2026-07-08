from __future__ import annotations

"""tool_proxy.py – wraps helpers from tools_augmented.py with
`@_make_tool` so that *smolagents* can infer JSON schemas.

Every docstring must contain an explicit description for **each** argument
so that the library's parser (`docstring_parser`) succeeds.  Earlier
versions omitted some descriptions which caused a
`DocstringParsingException`.  This file fixes that problem.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_category_id,
    get_category_total_aum,
    list_component_names_in_category,
    get_component_id,
    get_component_aum,
    get_average_component_aum,
    calculate_percentage,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Return the internal numeric id for a given asset-class category.

    Args:
        category_name: Human-readable category name (case-insensitive),
            for example "Multi-Asset", "Equity", etc.

    Returns:
        The integer ``category_id`` if the category exists, otherwise ``None``.
    """

    return get_category_id(category_name)


@_make_tool
def get_category_total_aum_tool(category_name: str, year: int) -> Optional[int]:
    """Return the roll-up total AUM for *category_name* in *year*.

    Args:
        category_name: Name of the broad asset-class category whose aggregate
            AUM is needed (e.g. "Multi-Asset").
        year: Four-digit fiscal year (e.g. 2014).

    Returns:
        Total AUM in **millions of USD** for the specified category/year, or
        ``None`` if the pair is not found in the database.
    """

    return get_category_total_aum(category_name, year)


@_make_tool
def list_component_names_in_category_tool(category_name: str) -> List[str]:
    """List *all* component names that sit under ``category_name``.

    Args:
        category_name: Category whose underlying component list is requested.

    Returns:
        A list of component names (strings).  If the category does not exist
        an empty list is returned.
    """

    return list_component_names_in_category(category_name)


@_make_tool
def get_component_id_tool(component_name: str) -> Optional[int]:
    """Return the internal id for the specified component.

    Args:
        component_name: Human-readable component name (case-insensitive),
            e.g. "Asset Allocation and Balanced".

    Returns:
        Integer ``component_id`` or ``None`` if the component is absent.
    """

    return get_component_id(component_name)


@_make_tool
def get_component_aum_tool(component_name: str, year: int) -> Optional[int]:
    """Return the AUM (in millions) for *component_name* during *year*.

    Args:
        component_name: Component whose AUM is requested.
        year: Four-digit fiscal year (e.g. 2014).

    Returns:
        AUM in millions (int) or ``None`` if data is unavailable.
    """

    return get_component_aum(component_name, year)


@_make_tool
def get_average_component_aum_tool(category_name: str, year: int) -> Optional[float]:
    """Return the arithmetic mean AUM of all components in *category_name* for *year*.

    Args:
        category_name: Category whose average component AUM should be
            calculated.
        year: Four-digit fiscal year.

    Returns:
        Mean AUM (float, millions) or ``None`` if the calculation cannot be
        performed (e.g. category missing).
    """

    return get_average_component_aum(category_name, year)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 2) -> str:
    """Compute ``part / whole`` as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value.  If zero or ``None`` the function returns an
            empty string so that downstream logic can handle it gracefully.
        decimals: Number of decimal places in the formatted output (default
            is 2).

    Returns:
        A string such as "48.44%" or an empty string if inputs are invalid.
    """

    return calculate_percentage(part, whole, decimals)

###############################################################################
# Public registry                                                             #
###############################################################################

TOOLS = [
    get_category_id_tool,
    get_category_total_aum_tool,
    list_component_names_in_category_tool,
    get_component_id_tool,
    get_component_aum_tool,
    get_average_component_aum_tool,
    calculate_percentage_tool,
]
