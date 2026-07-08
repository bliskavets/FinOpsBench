from __future__ import annotations

"""Proxy layer that exposes the helper functions defined in
`tools_augmented.py` as *smolagents*-compatible tools.

`agent_runner.py` imports the ``TOOLS`` list declared at the bottom of this
module and feeds the contained tool objects into a `ToolCallingAgent`.  Each
entry in that list must therefore be a function decorated with
`@smolagents.tools.tool`, whose docstring follows the Google-style convention
required by *smolagents* (every argument must be documented in an "Args:" block
and a "Returns:" section is mandatory).

Only the subset of functions actually referenced in the scenario’s system
prompt are surfaced.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level primitives implemented in `tools_augmented.py`
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_financial_years,
    get_net_sales_billion,
    list_monthly_interest_income,
    get_annual_interest_income,
    list_income_statement_items,
    get_effective_tax_rate,
)

###############################################################################
# Smolagents tool wrappers                                                    #
###############################################################################


@_make_tool
def list_financial_years_tool() -> List[int]:
    """Return all fiscal years for which *any* financial data exists.

    Args:
    Returns:
        A list of fiscal years (e.g. ``[2008, 2009, 2010]``) in ascending order.
    """

    return list_financial_years()


@_make_tool
def get_net_sales_billion_tool(year: int) -> float:
    """Return the company’s net-sales amount for the specified fiscal year.

    Args:
        year: Fiscal year for which to fetch the net-sales amount (e.g. ``2010``).

    Returns:
        Net-sales figure expressed in **billions** of US dollars.
    """

    return get_net_sales_billion(year)


@_make_tool
def list_monthly_interest_income_tool(year: int) -> List[float]:
    """Return the 12 monthly interest-income figures for *year*.

    Args:
        year: Fiscal year whose monthly interest-income amounts are requested.

    Returns:
        A list of **12** floats (millions of USD) ordered January → December.
    """

    return list_monthly_interest_income(year)


@_make_tool
def get_annual_interest_income_tool(year: int) -> float:
    """Return the *annual* interest-income amount for the chosen fiscal year.

    Args:
        year: Fiscal year for which to compute the annual interest-income value
            (e.g. ``2009``).

    Returns:
        Single float representing the total interest income for that year,
        expressed in **millions** of US dollars.
    """

    return get_annual_interest_income(year)


@_make_tool
def list_income_statement_items_tool(year: int) -> List[Tuple[str, float]]:
    """Return miscellaneous income-statement items for the specified year.

    Args:
        year: Fiscal year whose income-statement items are requested.

    Returns:
        A list of ``(item_name, amount_million)`` tuples.  Many of the items
        are irrelevant to the main task and are included merely as distractors.
    """

    return list_income_statement_items(year)


@_make_tool
def get_effective_tax_rate_tool(year: int) -> float:
    """Return the company’s effective income-tax rate for the given fiscal year.

    Args:
        year: Fiscal year whose effective tax rate is requested (e.g. ``2010``).

    Returns:
        Effective tax rate expressed as a percentage (e.g. ``24.0`` for 24 %).
    """

    return get_effective_tax_rate(year)


###############################################################################
# Public registry consumed by `agent_runner.py`                               #
###############################################################################

TOOLS = [
    list_financial_years_tool,
    get_net_sales_billion_tool,
    list_monthly_interest_income_tool,
    get_annual_interest_income_tool,
    list_income_statement_items_tool,
    get_effective_tax_rate_tool,
]
