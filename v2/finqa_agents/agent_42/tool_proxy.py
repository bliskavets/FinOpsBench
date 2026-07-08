from __future__ import annotations

"""tool_proxy.py

This file exposes the *exact* same helper functions that are implemented in
`tools_augmented.py` but wraps every function with the `@_make_tool` decorator
from *smolagents* so that they can be consumed by a `ToolCallingAgent`.

The exported symbol `TOOLS` is the list that `agent_runner.py` imports and hands
over to the agent at runtime.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers imported from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    list_company_names,
    get_component_id,
    list_revenue_components,
    get_component_revenue,
    get_total_revenue,
    get_category_revenues,
    compute_percentage,
    get_average_component_revenue,
    get_random_financial_fact,
)

# ---------------------------------------------------------------------------
# Public wrappers – every argument must be documented for schema generation
# ---------------------------------------------------------------------------


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier of *company_name*.

    Args:
        company_name: Name of the company to look up (case-insensitive).

    Returns:
        The `company_id` primary-key value taken from the database.
    """

    return get_company_id(company_name)


@_make_tool
def list_company_names_tool() -> List[str]:
    """List all company names present in the database.

    Returns:
        Alphabetically sorted list of company names.
    """

    return list_company_names()


@_make_tool
def get_component_id_tool(component_name: str) -> int:
    """Return the identifier of a revenue component.

    Args:
        component_name: Exact component name, e.g. "Variable-Interest Entities (VIEs)".

    Returns:
        Component primary-key identifier.
    """

    return get_component_id(component_name)


@_make_tool
def list_revenue_components_tool(category: Optional[str] = None) -> List[str]:
    """List the available revenue components.

    Args:
        category: Optional component category filter.  If *None* all components
            are returned; otherwise only those whose category matches exactly.

    Returns:
        List of component names satisfying the filter.
    """

    return list_revenue_components(category)


@_make_tool
def get_component_revenue_tool(company_id: int, component_id: int, year: int) -> float:
    """Return revenue (in millions USD) for a single component.

    Args:
        company_id: Numeric identifier of the company.
        component_id: Numeric identifier of the revenue component.
        year: Fiscal year (e.g. 2003).

    Returns:
        Revenue in millions of U.S. dollars.
    """

    return get_component_revenue(company_id, component_id, year)


@_make_tool
def get_total_revenue_tool(company_id: int, year: int) -> float:
    """Return the firm's *total* revenue for the given fiscal year.

    Args:
        company_id: Numeric identifier of the company.
        year: Fiscal year (e.g. 2003).

    Returns:
        Total revenue in millions of U.S. dollars.
    """

    return get_total_revenue(company_id, year)


@_make_tool
def get_category_revenues_tool(company_id: int, category: str, year: int) -> Dict[str, float]:
    """Return revenues for *all* components that belong to *category*.

    Args:
        company_id: Numeric identifier of the company.
        category: Component category name (e.g. "Markets").
        year: Fiscal year.

    Returns:
        Mapping {component_name: revenue_in_millions}.
    """

    return get_category_revenues(company_id, category, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute `part / whole * 100` and format as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value.
        decimals: Number of decimal places to include (default 1).

    Returns:
        Percentage string like "7.5%".
    """

    return compute_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def get_average_component_revenue_tool(
    company_id: int, component_id: int, start_year: int, end_year: int
) -> float:
    """Return the average annual revenue for *component_id* between two years.

    Args:
        company_id: Numeric identifier of the company.
        component_id: Numeric identifier of the revenue component.
        start_year: First year in the range (inclusive).
        end_year: Last year in the range (inclusive).

    Returns:
        Average revenue (millions USD) over the specified period.
    """

    return get_average_component_revenue(company_id, component_id, start_year, end_year)


@_make_tool
def get_random_financial_fact_tool(company_id: int) -> str:
    """Return a random finance-related fun fact about the company.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        A whimsical fact string (purely informational).
    """

    return get_random_financial_fact(company_id)


# ---------------------------------------------------------------------------
# Registry consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id_tool,
    list_company_names_tool,
    get_component_id_tool,
    list_revenue_components_tool,
    get_component_revenue_tool,
    get_total_revenue_tool,
    get_category_revenues_tool,
    compute_percentage_tool,
    # Extra / distraction tools
    get_average_component_revenue_tool,
    get_random_financial_fact_tool,
]
