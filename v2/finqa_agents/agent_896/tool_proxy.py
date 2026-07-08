from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions defined in *tools_augmented.py*
so that they can be invoked by a HuggingFace **smolagents** `ToolCallingAgent`.
Each helper is wrapped by the `@_make_tool` decorator which turns a normal
Python function into a JSON-schema compliant tool description that the agent
runtime understands.

IMPORTANT:  The docstring *must* enumerate every argument under an ``Args:``
section; otherwise `smolagents` will refuse to build the JSON schema (see the
exception raised earlier).  Therefore every wrapped function below contains a
fully specified docstring.
"""

from typing import List, Tuple, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_obligation_categories as _list_all_obligation_categories,
    get_obligation_category_id as _get_obligation_category_id,
    get_category_total_for_year as _get_category_total_for_year,
    list_liability_components as _list_liability_components,
    get_component_amount as _get_component_amount,
    calculate_percentage as _calculate_percentage,
    get_market_forecast as _get_market_forecast,
    dump_components_json as _dump_components_json,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################


@_make_tool
def list_all_obligation_categories_tool() -> List[str]:
    """Return the names of every *obligation category* present in the database.

    This is typically the first discovery step an agent will perform so that
    it knows which categories exist (e.g. "other long-term liabilities").

    Args:
        None
    Returns:
        A list of category names, each as a string.
    """

    return _list_all_obligation_categories()


@_make_tool
def get_obligation_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Translate a human-readable *category name* to its internal identifier.

    Args:
        category_name: Exact text label of the category as stored in the DB
            (for example ``"other long-term liabilities"``).

    Returns:
        Integer ``category_id`` that uniquely identifies the category in the
        database.
    """

    return _get_obligation_category_id(category_name)


@_make_tool
def get_category_total_for_year_tool(category_id: int, fiscal_year: int) -> int:
    """Fetch the *total amount* (in millions USD) for a category and year.

    Args:
        category_id: The numeric identifier obtained from
            ``get_obligation_category_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        The total amount (integer, millions of U.S. dollars).
    """

    return _get_category_total_for_year(category_id, fiscal_year)


@_make_tool
def list_liability_components_tool(category_id: int, fiscal_year: int) -> List[Tuple[str, int]]:
    """List all component entries for an obligation category in a given year.

    Args:
        category_id: Numeric identifier of the obligation category.
        fiscal_year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        A list of ``(component_name, amount_mil)`` tuples.  ``amount_mil`` is
        an integer representing millions USD.
    """

    return _list_liability_components(category_id, fiscal_year)


@_make_tool
def get_component_amount_tool(category_id: int, fiscal_year: int, keyword: str) -> int:
    """Return the amount for the *first* component whose name contains *keyword*.

    Args:
        category_id: Numeric identifier of the obligation category.
        fiscal_year: Four-digit fiscal year (e.g. ``2013``).
        keyword: Case-insensitive substring to search for inside the component
            name (e.g. ``"pension"``).

    Returns:
        Amount (integer, millions USD) of the matching component.
    """

    return _get_component_amount(category_id, fiscal_year, keyword)


@_make_tool
def calculate_percentage_tool(part: Union[int, float], whole: Union[int, float], precision: int = 1) -> str:
    """Compute ``part / whole`` as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.
        precision: Number of digits after the decimal point in the resulting
            percentage string (default ``1``).

    Returns:
        Formatted percentage such as ``"4.1%"``.
    """

    return _calculate_percentage(part, whole, precision)

###############################################################################
#                        Distractor / supplementary tools                     #
###############################################################################


@_make_tool
def get_market_forecast_tool(year: int) -> str:
    """Retrieve the analyst market forecast text for a specific fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        A plain-text forecast.  This tool is *not* required to solve the main
        task but is offered to provide a realistic noisy environment.
    """

    return _get_market_forecast(year)


@_make_tool
def dump_components_json_tool(category_id: int, fiscal_year: int) -> str:
    """Return the liability components for *category/year* encoded as JSON.

    Args:
        category_id: Numeric identifier of the obligation category.
        fiscal_year: Four-digit fiscal year (e.g. ``2013``).

    Returns:
        A JSON-formatted string mapping component names to amounts.
    """

    return _dump_components_json(category_id, fiscal_year)

###############################################################################
#                         List of tools exported to agent                     #
###############################################################################

TOOLS = [
    list_all_obligation_categories_tool,
    get_obligation_category_id_tool,
    get_category_total_for_year_tool,
    list_liability_components_tool,
    get_component_amount_tool,
    calculate_percentage_tool,
    get_market_forecast_tool,  # noise / distraction
    dump_components_json_tool,  # noise / distraction
]
