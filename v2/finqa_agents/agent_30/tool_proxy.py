from __future__ import annotations

"""tool_proxy.py
Expose the domain-specific helper functions implemented in *tools_augmented.py*
so they can be called by a HuggingFace *smolagents* ToolCallingAgent.

The runner (agent_runner.py) simply imports the **TOOLS** list defined here
and passes it to smolagents.  Therefore the only public artefact this module
must export is that list of decorated callables.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions we want to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_receivable_components,
    get_receivable_component_amount,
    compute_sum,
    calculate_percentage_change,
    #  Distraction helpers ---------------------------------------------------
    list_available_currencies,
    get_fx_rate,
)

###############################################################################
# Wrap each underlying Python helper in @_make_tool so the LLM can invoke it.
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year for which any trade-receivable *component* is
    stored in the database.

    Args:
        None
    Returns:
        A sorted list of fiscal-year integers, e.g. ``[2014, 2015, 2016]``.
    """
    return list_available_years()


@_make_tool
def list_receivable_components_tool(year: int) -> List[str]:
    """List all receivable *component* names that exist for a given fiscal year.

    Args:
        year: Fiscal year of interest (e.g., ``2016``).
    Returns:
        Alphabetically-sorted list of component names such as
        ``["allowance", "billed", "unbilled"]``.
    """
    return list_receivable_components(year)


@_make_tool
def get_receivable_component_amount_tool(year: int, component: str) -> float:
    """Fetch the monetary amount (in *millions of USD*) for **one** receivable
    component in a given year.

    Args:
        year: Fiscal year (e.g., ``2015``).
        component: Component name, e.g. ``"billed"`` or ``"unbilled"``.
    Returns:
        Numeric amount expressed in millions of U.S. dollars.
    """
    return get_receivable_component_amount(year, component)


@_make_tool
def compute_sum_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        values: List of numeric values to add.
    Returns:
        The sum of *values* as a float.
    """
    return compute_sum(values)


@_make_tool
def calculate_percentage_change_tool(current_value: float, prior_value: float) -> float:
    """Compute the percentage change between two values using the formula
    ``(current − prior) / prior × 100``.

    Args:
        current_value: The more recent (current-period) figure.
        prior_value:  The comparison (prior-period) figure.
    Returns:
        Percentage change expressed as a *float*.  The value is **not** rounded
        so the caller can choose the desired precision.
    """
    return calculate_percentage_change(current_value, prior_value)


# ----------------------------- Distraction tools -----------------------------

@_make_tool
def list_available_currencies_tool() -> List[str]:
    """Return the ISO currency codes for which FX rates are stored.

    Args:
        None
    Returns:
        List of ISO currency codes, e.g. ``["EUR", "GBP", "JPY"]``.
    """
    return list_available_currencies()


@_make_tool
def get_fx_rate_tool(currency: str, year: int) -> float:
    """Retrieve the exchange-rate figure (currency → USD) for a given year.
    This is a *distractor* tool; it is not needed to answer the main question.

    Args:
        currency: ISO currency code, e.g. ``"EUR"``.
        year: Fiscal year, e.g. ``2016``.
    Returns:
        Exchange rate expressed as a float.
    """
    return get_fx_rate(currency, year)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_years_tool,
    list_receivable_components_tool,
    get_receivable_component_amount_tool,
    compute_sum_tool,
    calculate_percentage_change_tool,
    # Distraction helpers
    list_available_currencies_tool,
    get_fx_rate_tool,
]
