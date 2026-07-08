from __future__ import annotations

"""tool_proxy.py – expose the helper functions from ``tools_augmented.py`` as
*smolagents* JSON-schema aware tools.

Each wrapper MUST have a docstring that contains an "Args:" section which
describes every parameter – otherwise *smolagents* fails when building the
JSON schema.  The traceback we saw stemmed from that exact omission.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool  # decorator that registers a tool

# ---------------------------------------------------------------------------
# Business-logic functions that actually hit the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_fuel_stats,
    get_fuel_expense_millions,
    get_fuel_share_percentage,
    compute_total_operating_expenses,
    # The following are purely contextual / distractors
    get_average_crude_oil_price,
    list_operating_expense_components,
    get_total_revenue,
)

###############################################################################
# Core tools – necessary to derive the final answer                           #
###############################################################################

@_make_tool
def list_years_with_fuel_stats_tool() -> List[int]:
    """Return a sorted list of fiscal years that have flight-fuel statistics.

    Args:
    Returns:
        A list of integer years (e.g., ``[2014, 2015, 2016, 2017, 2018, 2019]``).
    """
    return list_years_with_fuel_stats()


@_make_tool
def get_fuel_expense_millions_tool(year: int) -> float:
    """Retrieve aircraft fuel expense for a fiscal year.

    Args:
        year: Fiscal year whose aircraft-fuel expense should be returned
            (example: ``2017``).
    Returns:
        Fuel expense expressed in USD *millions* for the given ``year``.
    """
    return get_fuel_expense_millions(year)


@_make_tool
def get_fuel_share_percentage_tool(year: int) -> float:
    """Retrieve what share of total operating expenses fuel represented.

    Args:
        year: Fiscal year for which to return the fuel-expense share – value
            such as ``2017``.
    Returns:
        Percentage (e.g., ``19.6`` meaning 19.6 %).
    """
    return get_fuel_share_percentage(year)


@_make_tool
def compute_total_operating_expenses_tool(
    fuel_expense_mil: float,
    fuel_share_pct: float,
) -> float:
    """Compute total operating expenses from fuel statistics.

    Formula used::

        total_opex = fuel_expense_mil / (fuel_share_pct / 100)

    Args:
        fuel_expense_mil: Aircraft-fuel expense in USD millions.
        fuel_share_pct:  Percentage share that the fuel expense represents of
            total operating expenses (for example ``19.6``).
    Returns:
        Total operating expenses expressed in USD millions.
    """
    return compute_total_operating_expenses(fuel_expense_mil, fuel_share_pct)

###############################################################################
# Distraction / contextual tools – not required for the optimal reasoning    #
###############################################################################

@_make_tool
def get_average_crude_oil_price_tool(year: int) -> float:
    """Average crude-oil price for a year (contextual, not essential).

    Args:
        year: Fiscal year (e.g., ``2017``).
    Returns:
        Average spot price for crude oil in USD per barrel.
    """
    return get_average_crude_oil_price(year)


@_make_tool
def list_operating_expense_components_tool(year: int) -> List[Tuple[str, float]]:
    """Return a breakdown of operating expenses for a fiscal year.

    Args:
        year: Fiscal year (e.g., ``2017``).
    Returns:
        A list of tuples ``(component_name, expense_mil)`` where
        ``expense_mil`` is expressed in USD millions.
    """
    return list_operating_expense_components(year)


@_make_tool
def get_total_revenue_tool(year: int) -> float:
    """Retrieve the company's total revenue for a fiscal year (decoy data).

    Args:
        year: Fiscal year (e.g., ``2017``).
    Returns:
        Total revenue in USD millions.
    """
    return get_total_revenue(year)

# ---------------------------------------------------------------------------
# Aggregate into the list that agent_runner.py expects.
# ---------------------------------------------------------------------------

TOOLS = [
    list_years_with_fuel_stats_tool,
    get_fuel_expense_millions_tool,
    get_fuel_share_percentage_tool,
    compute_total_operating_expenses_tool,
    # Distraction tools below – kept to match the environment
    get_average_crude_oil_price_tool,
    list_operating_expense_components_tool,
    get_total_revenue_tool,
]

__all__ = ["TOOLS"]