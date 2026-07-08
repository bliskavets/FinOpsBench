"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Smolagents *tool proxy* that re-exports the public helper functions defined in
`tools_augmented.py` as JSON-schema aware tools via the `@tool` decorator coming
from the *smolagents* framework.  The set (and order) of tools mirrors the
wrappers already used inside `agent.py` so that `agent_runner.py` can import the
`TOOLS` list and pass it directly to `ToolCallingAgent`.
"""
from __future__ import annotations

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific helper functions (pure business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_total_debt_repurchase_cost,
    list_all_cost_components,
    list_components_for_fiscal_year,
    get_component_amount,
    get_breakdown_for_fiscal_year,
    get_share_repurchase_cash_spent,
    get_debt_maturity_amount,
)

###############################################################################
# Decorated wrappers – transformed into schema-aware *Tool* objects            #
###############################################################################

@_make_tool
def get_total_debt_repurchase_cost_tool(fiscal_year: int) -> float:  # noqa: D401
    """Return the *aggregate* debt-repurchase cost booked for a fiscal year.

    Args:
        fiscal_year (int): Fiscal year (e.g., ``2005``).

    Returns:
        float: Total debt-repurchase cost (millions USD).
    """

    return get_total_debt_repurchase_cost(fiscal_year)


@_make_tool
def list_all_cost_components_tool() -> List[str]:  # noqa: D401
    """List every cost-component name tracked by the finance system.

    Returns:
        List[str]: Alphabetically-sorted list of cost-component names.
    """

    return list_all_cost_components()


@_make_tool
def list_components_for_fiscal_year_tool(fiscal_year: int) -> List[str]:  # noqa: D401
    """Return component names that have non-zero amounts in a fiscal year.

    Args:
        fiscal_year (int): Fiscal year to inspect.

    Returns:
        List[str]: Alphabetically-sorted component names.
    """

    return list_components_for_fiscal_year(fiscal_year)


@_make_tool
def get_component_amount_tool(fiscal_year: int, component_name: str) -> float:  # noqa: D401
    """Return the amount booked for *component_name* in *fiscal_year*.

    Args:
        fiscal_year (int): Fiscal year (e.g., ``2005``).
        component_name (str): Exact component name (case-insensitive).

    Returns:
        float: Amount in millions of USD.
    """

    return get_component_amount(fiscal_year, component_name)


@_make_tool
def get_breakdown_for_fiscal_year_tool(
    fiscal_year: int,
) -> List[Tuple[str, float]]:  # noqa: D401
    """Return the full (component, amount) breakdown for a fiscal year.

    Args:
        fiscal_year (int): Fiscal year of interest.

    Returns:
        List[Tuple[str, float]]: Tuples of (component_name, amount_mn).
    """

    return get_breakdown_for_fiscal_year(fiscal_year)


# ---------------------------------------------------------------------------
# Decoy / supplementary tools – not required for the optimal reasoning path
# ---------------------------------------------------------------------------

@_make_tool
def get_share_repurchase_cash_spent_tool(fiscal_year: int) -> float:  # noqa: D401
    """Return the cash spent on share buy-backs in a fiscal year.

    Args:
        fiscal_year (int): Fiscal year to query.

    Returns:
        float: Cash spent (millions USD).
    """

    return get_share_repurchase_cash_spent(fiscal_year)


@_make_tool
def get_debt_maturity_amount_tool(fiscal_year: int, maturity_type: str) -> float:  # noqa: D401
    """Return the amount of a specific debt maturity coming due.

    Args:
        fiscal_year (int): Fiscal year of interest.
        maturity_type (str): Description of the maturity category.

    Returns:
        float: Amount in millions of USD.
    """

    return get_debt_maturity_amount(fiscal_year, maturity_type)

###############################################################################
# Public list consumed by `agent_runner.py`                                   #
###############################################################################

TOOLS = [
    get_total_debt_repurchase_cost_tool,
    list_all_cost_components_tool,
    list_components_for_fiscal_year_tool,
    get_component_amount_tool,
    get_breakdown_for_fiscal_year_tool,
    get_share_repurchase_cash_spent_tool,  # decoy
    get_debt_maturity_amount_tool,         # decoy
]
