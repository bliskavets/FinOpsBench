from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the Python helpers contained in *tools_augmented.py* as **callable
smolagents tools** so that `agent_runner.py` (or any other consumer) can wire
an LLM agent to them.

The pattern is straightforward:
1. Import the low-level helper from *tools_augmented.py*.
2. Decorate a thin wrapper with `@_make_tool` so that *smolagents* recognises
   it as an invocable tool.
3. Collect every wrapper inside the public `TOOLS` list – this is what
   `agent_runner.py` imports and feeds into the agent constructor.

The wrappers add helpful docstrings (surfaced to the LLM), but otherwise just
pass through to the underlying helper.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_categories_for_year,
    list_components,
    get_component_amount,
    get_year_total_reorg_amount,
    compute_percentage,
    # Decoys / noise helpers
    get_interest_expense,
    list_currencies_for_year,
    get_average_fx_rate,
)

###############################################################################
# Core tools – required to solve the target financial-analysis task
###############################################################################


@_make_tool
def list_categories_for_year_tool(year: int) -> List[str]:
    """Return all reorganisation *category* names that have data for `year`.

    Args:
        year: Fiscal year of interest (e.g. ``2013``).
    Returns:
        A sorted list with the distinct category names.
    """

    return list_categories_for_year(year)


@_make_tool
def list_components_tool(category_name: str, year: int) -> List[str]:
    """List component names inside a category for the given year.

    Args:
        category_name: Exact category label in the database.
        year: Fiscal year.
    Returns:
        A sorted list of component names.
    """

    return list_components(category_name, year)


@_make_tool
def get_component_amount_tool(category_name: str, component_name: str, year: int) -> Optional[float]:
    """Return the monetary amount (USD millions) for one component.

    Args:
        category_name: Category to which the component belongs.
        component_name: Component whose amount is requested.
        year: Fiscal year.
    Returns:
        Amount in *millions* of USD, or ``None`` if not found.
    """

    return get_component_amount(category_name, component_name, year)


@_make_tool
def get_year_total_reorg_amount_tool(year: int) -> Optional[float]:
    """Return the grand-total of all reorganisation items for `year`.

    Args:
        year: Fiscal year.
    Returns:
        Total amount (USD millions) or ``None`` if unavailable.
    """

    return get_year_total_reorg_amount(year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, digits: int = 1) -> str:
    """Convert ``part / whole`` into a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        digits: Decimal places in the final string (default ``1``).
    Returns:
        A human-readable percentage such as ``"65.3%"``.
    """

    return compute_percentage(part, whole, digits)

###############################################################################
# Supplementary / distraction tools – *not* needed for the optimal solution
###############################################################################


@_make_tool
def get_interest_expense_tool(year: int) -> Optional[float]:
    """Return the company's net interest expense for `year` (noise).

    Args:
        year: Fiscal year.
    Returns:
        Net interest expense (USD millions) or ``None``.
    """

    return get_interest_expense(year)


@_make_tool
def list_currencies_for_year_tool(year: int) -> List[str]:
    """List ISO currency codes that have an FX rate recorded for `year`.

    Args:
        year: Fiscal year.
    Returns:
        A list of ISO currency strings (e.g. ``["BRL", "VEF"]``).
    """

    return list_currencies_for_year(year)


@_make_tool
def get_average_fx_rate_tool(year: int, currency: str) -> Optional[float]:
    """Return the average FX rate for *currency* in *year* (noise).

    Args:
        year: Fiscal year.
        currency: ISO currency code.
    Returns:
        Average FX rate or ``None`` if missing.
    """

    return get_average_fx_rate(year, currency)

###############################################################################
# Public export – the list imported by agent_runner.py
###############################################################################

TOOLS = [
    # Core tools
    list_categories_for_year_tool,
    list_components_tool,
    get_component_amount_tool,
    get_year_total_reorg_amount_tool,
    compute_percentage_tool,
    # Decoys / noise tools
    get_interest_expense_tool,
    list_currencies_for_year_tool,
    get_average_fx_rate_tool,
]