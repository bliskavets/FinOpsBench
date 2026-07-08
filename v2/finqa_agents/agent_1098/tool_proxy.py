from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes every primitive from *tools_augmented.py*
through the `@tool` decorator provided by Hugging-Face's *smolagents* package.

The file is intentionally **light-weight** – it simply wraps the real business
logic so that `agent_runner.py` (or any other consumer) can import the list
`TOOLS` and hand it to a `ToolCallingAgent`.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export the underlying business logic
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_by_year_range,
    list_component_types,
    get_acquisition_year,
    get_components_for_acquisition,
    get_component_amount,
    get_amount_by_category,
    calculate_percentage,
    get_total_consideration,
    get_acquired_technology_amount,
)

###############################################################################
#  Tool wrappers (decorated so that *smolagents* can inspect the signature)   #
###############################################################################


@_make_tool
def list_acquisitions_by_year_range_tool(start_year: int, end_year: int) -> List[str]:
    """Return every acquisition that closed between *start_year* and *end_year*.

    Args:
        start_year: First year of the range (inclusive).
        end_year:   Last year of the range (inclusive).

    Returns:
        Alphabetically-sorted list of acquisition names.
    """

    return list_acquisitions_by_year_range(start_year, end_year)


@_make_tool
def list_component_types_tool() -> List[str]:
    """Return all distinct component-type names present in the dataset.

    Returns:
        A sorted list of component-type names (e.g. goodwill, tradename).
    """

    return list_component_types()


@_make_tool
def get_acquisition_year_tool(acquisition_name: str) -> Optional[int]:
    """Look up the fiscal year in which *acquisition_name* closed.

    Args:
        acquisition_name: Exact name of the acquisition.

    Returns:
        The closing year, or *None* if the acquisition is unknown.
    """

    return get_acquisition_year(acquisition_name)


@_make_tool
def get_components_for_acquisition_tool(acquisition_name: str) -> List[Tuple[str, float]]:
    """Return every (component_name, amount_millions) pair for an acquisition.

    Args:
        acquisition_name: Exact name of the acquisition.

    Returns:
        List of (component, amount in millions) tuples.
    """

    return get_components_for_acquisition(acquisition_name)


@_make_tool
def get_component_amount_tool(acquisition_name: str, component_name: str) -> Optional[float]:
    """Return the amount (in millions) allocated to a single component.

    Args:
        acquisition_name: Exact name of the acquisition.
        component_name:   Name of the component to retrieve (case-insensitive).

    Returns:
        Amount in millions, or *None* if the component is missing.
    """

    return get_component_amount(acquisition_name, component_name)


@_make_tool
def get_amount_by_category_tool(acquisition_name: str, category: str) -> Optional[float]:
    """Aggregate all component amounts that belong to *category*.

    Args:
        acquisition_name: Exact name of the acquisition.
        category:         Component category (e.g. "intangible", "tangible").

    Returns:
        Sum of amounts in millions, or *None* if the category is absent.
    """

    return get_amount_by_category(acquisition_name, category)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Convert *numerator/denominator* into a human-readable percentage string.

    Args:
        numerator:   Numerator of the fraction.
        denominator: Denominator of the fraction (must not be zero).
        decimals:    Number of decimal places (default: 1).

    Returns:
        Percentage string such as "14.6%".
    """

    return calculate_percentage(numerator, denominator, decimals)


@_make_tool
def get_total_consideration_tool(acquisition_name: str) -> Optional[float]:
    """Shortcut for obtaining the "total consideration" amount of an acquisition.

    Args:
        acquisition_name: Exact name of the acquisition.

    Returns:
        Amount in millions, or *None* if the line item is absent.
    """

    return get_total_consideration(acquisition_name)


@_make_tool
def get_acquired_technology_amount_tool(acquisition_name: str) -> Optional[float]:
    """Return the amount labelled "acquired technology" for an acquisition.

    Args:
        acquisition_name: Exact name of the acquisition.

    Returns:
        Amount in millions, or *None* if the line item is absent.
    """

    return get_acquired_technology_amount(acquisition_name)


###############################################################################
#  Public export: list of tool callables to be consumed by *agent_runner.py*  #
###############################################################################

TOOLS = [
    list_acquisitions_by_year_range_tool,
    list_component_types_tool,
    get_acquisition_year_tool,
    get_components_for_acquisition_tool,
    get_component_amount_tool,
    get_amount_by_category_tool,
    calculate_percentage_tool,
    get_total_consideration_tool,
    get_acquired_technology_amount_tool,
]
