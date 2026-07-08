from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions from ``tools_augmented.py`` as *smolagents* tools.
Every wrapper keeps the **same public name** that appears inside the system
prompt so the LLM can reference them directly.  The only reason these wrappers
exist is to decorate the underlying helpers with `@_make_tool`, which makes
smolagents generate the JSON-schema needed for structured tool calls.

IMPORTANT:  `smolagents` is *strict* about docstrings – **all** parameters must
be documented.  If a parameter is missing from the *Args* section the package
raises ``DocstringParsingException`` during import time.  Therefore every tool
below includes explicit *Args* / *Returns* entries.
"""

from typing import List, Tuple, Optional, Union

from smolagents.tools import tool as _make_tool  # smolagents decorator

# ---------------------------------------------------------------------------
# Import the concrete implementations under private aliases so we don’t shadow
# the public wrapper names.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_expense_component_id as _get_expense_component_id_impl,
    get_component_amount_millions as _get_component_amount_millions_impl,
    get_component_percent_of_total as _get_component_percent_of_total_impl,
    calculate_total_operating_expenses as _calculate_total_operating_expenses_impl,
    get_fuel_expense_millions as _get_fuel_expense_millions_impl,
    get_fuel_percentage_of_total as _get_fuel_percentage_of_total_impl,
    list_components_for_year as _list_components_for_year_impl,
    get_average_fuel_price_per_gallon as _get_average_fuel_price_per_gallon_impl,
    estimate_total_operating_expenses_by_summing as _estimate_total_operating_expenses_by_summing_impl,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################


@_make_tool
def get_expense_component_id(component_name: str) -> Optional[int]:
    """Return the internal *component_id* associated with *component_name*.

    Args:
        component_name: Name of the expense component (e.g. ``"Fuel"``).

    Returns:
        The numeric component identifier, or ``None`` if the component is not
        present in the database.
    """

    return _get_expense_component_id_impl(component_name)


@_make_tool
def get_component_amount_millions(year: int, component_id: int) -> Optional[float]:
    """Return the *amount* (USD-millions) for a component in a given year.

    Args:
        year: Fiscal year (e.g. ``2014``).
        component_id: Identifier obtained from ``get_expense_component_id``.

    Returns:
        The expense amount expressed in millions of USD, or ``None`` if the
        record is missing.
    """

    return _get_component_amount_millions_impl(year, component_id=component_id)


@_make_tool
def get_component_percent_of_total(year: int, component_id: int) -> Optional[float]:
    """Return what percentage of total expenses the component represents.

    Args:
        year: Fiscal year (e.g. ``2014``).
        component_id: Identifier obtained from ``get_expense_component_id``.

    Returns:
        The percentage (e.g. ``33.2`` means *33.2 %*) or ``None`` if data is
        not available.
    """

    return _get_component_percent_of_total_impl(year, component_id=component_id)


@_make_tool
def calculate_total_operating_expenses(
    component_amount_millions: Union[int, float],
    percent_of_total: Union[int, float],
) -> float:
    """Derive *total* operating expenses from one component’s amount & share.

    Args:
        component_amount_millions: Absolute amount of the component expressed
            in millions of USD.
        percent_of_total: The component’s share of total expenses expressed as
            a percentage (e.g. ``33.2`` for *33.2 %*).

    Returns:
        The calculated total mainline operating expenses (millions USD).
    """

    return _calculate_total_operating_expenses_impl(
        component_amount_millions, percent_of_total
    )


@_make_tool
def get_fuel_expense_millions(year: int) -> Optional[float]:
    """Return aircraft-fuel expense (millions USD) for the specified *year*.

    Args:
        year: Fiscal year.

    Returns:
        Fuel expense in millions of USD, or ``None`` if the year is missing.
    """

    return _get_fuel_expense_millions_impl(year)


@_make_tool
def get_fuel_percentage_of_total(year: int) -> Optional[float]:
    """Return what percentage of total expenses fuel represented in *year*.

    Args:
        year: Fiscal year.

    Returns:
        Percentage figure (e.g. ``21.6`` means *21.6 %*) or ``None`` if data
        is unavailable.
    """

    return _get_fuel_percentage_of_total_impl(year)


@_make_tool
def list_components_for_year(year: int) -> List[Tuple[str, float, float]]:
    """List all expense components with their amounts & percentages.

    Args:
        year: Fiscal year.

    Returns:
        A list of tuples ``(component_name, amount_millions, percent_total)``
        sorted by the component’s internal id.
    """

    return _list_components_for_year_impl(year)


@_make_tool
def get_average_fuel_price_per_gallon(year: int) -> Optional[float]:
    """Return the average jet-fuel price per gallon (USD) for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Average price per gallon in USD, or ``None`` if the figure is absent.
    """

    return _get_average_fuel_price_per_gallon_impl(year)


@_make_tool
def estimate_total_operating_expenses_by_summing(year: int) -> Optional[float]:
    """Alternative path – sum all components to estimate total expenses.

    Args:
        year: Fiscal year.

    Returns:
        Total operating expenses (millions USD) computed by summing all
        components, or ``None`` if the year is not present in the DB.
    """

    return _estimate_total_operating_expenses_by_summing_impl(year)


###############################################################################
# Aggregate all tool objects so `agent_runner.py` can import them via TOOLS.  #
###############################################################################

TOOLS = [
    get_expense_component_id,
    get_component_amount_millions,
    get_component_percent_of_total,
    calculate_total_operating_expenses,
    get_fuel_expense_millions,
    get_fuel_percentage_of_total,
    list_components_for_year,
    get_average_fuel_price_per_gallon,
    estimate_total_operating_expenses_by_summing,
]