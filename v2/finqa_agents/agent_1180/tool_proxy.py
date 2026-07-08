from __future__ import annotations

"""
tool_proxy.py
-------------
Expose the helpers from *tools_augmented.py* to the `smolagents` framework so
that `agent_runner.py` can build a `ToolCallingAgent` that understands – via
JSON schema – how to invoke each tool.

Every wrapper must have a docstring that fully documents *all* parameters;
otherwise `smolagents` (≥ 0.6) raises a `DocstringParsingException` when it
tries to auto-generate an OpenAI tool schema.  A missing *year* description in
an earlier revision triggered exactly such an error.  This version fixes that
issue and brings every docstring up to spec.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_commitment_categories,
    get_commitment_amount,
    get_yearly_total,
    get_grand_total_commitments,
    get_credit_rating,
    get_liquidity_component,
)

###############################################################################
# Core tools – required for the optimal reasoning chain
###############################################################################


@_make_tool
def list_all_commitment_categories_tool() -> List[str]:
    """Return the complete set of commitment categories in the database.

    Returns:
        List[str]: Example – ["operating leases", "capital leases", ...].
    """

    return list_all_commitment_categories()


@_make_tool
def get_commitment_amount_tool(category: str, year: str) -> float:
    """Return the contractual amount (in *millions*) for *category* in *year*.

    Args:
        category (str): One value returned by
            :pyfunc:`list_all_commitment_categories_tool`.
        year (str): Fiscal-year bucket – "2015", "2016", "2017", "2018",
            "2019", or "thereafter".

    Returns:
        float: Dollar amount in millions.  If the pair is absent the function
        returns **0.0**.
    """

    return get_commitment_amount(category, year)


@_make_tool
def get_yearly_total_tool(year: str) -> float:
    """Return the aggregate commitments (all categories) for a given *year*.

    Args:
        year (str): Fiscal-year bucket for which the total is requested
            (e.g. "2017", "thereafter").

    Returns:
        float: Dollar amount in millions covering *all* commitment categories
        for that year.
    """

    return get_yearly_total(year)


@_make_tool
def get_grand_total_commitments_tool() -> float:
    """Return the grand-total contractual commitments across **all** periods.

    Returns:
        float: Grand total expressed in millions of dollars.
    """

    return get_grand_total_commitments()

###############################################################################
# Supplementary / distraction tools – included for completeness
###############################################################################


@_make_tool
def get_credit_rating_tool(agency: str, term: str = "long") -> str:
    """Return the credit-rating symbol assigned by a rating *agency*.

    Args:
        agency (str): Rating-agency name, e.g. "Moody's".
        term (str, optional): "long" for the long-term rating or "short" for
            the short-term rating.  Defaults to "long".

    Returns:
        str: The requested rating symbol.
    """

    return get_credit_rating(agency, term)


@_make_tool
def get_liquidity_component_tool(component: str) -> float:
    """Return the amount (in millions) held in a liquidity *component*.

    Args:
        component (str): Liquidity component name such as "cash" or
            "short_term_investments".

    Returns:
        float: Dollar amount in millions.
    """

    return get_liquidity_component(component)

###############################################################################
# List of tool callables consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_all_commitment_categories_tool,
    get_commitment_amount_tool,
    get_yearly_total_tool,
    get_grand_total_commitments_tool,
    # distraction helpers
    get_credit_rating_tool,
    get_liquidity_component_tool,
]
