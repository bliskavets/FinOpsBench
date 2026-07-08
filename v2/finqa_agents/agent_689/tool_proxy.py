from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the **TOOLS** list that `agent_runner.py` expects.
Each element in **TOOLS** is a wrapper around the concrete implementation
provided in *tools_augmented.py*.  The wrappers are decorated with
`@_make_tool` from *smolagents*, which turns them into objects compatible
with the function-calling interface used by *smolagents*’ LLM agents.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business logic imported from the scenario's toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    list_reserve_types as _list_reserve_types,
    list_regions as _list_regions,
    get_reserve_amount as _get_reserve_amount,
    sum_values as _sum_values,
    calculate_percentage as _calculate_percentage,
    get_random_financial_tip as _get_random_financial_tip,
)

###############################################################################
# smolagents function wrappers                                                #
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company name present in the synthetic finance database.

    Returns:
        List[str]: Alphabetically sorted company names.
    """

    return _list_companies()


@_make_tool
def list_reserve_types_tool() -> List[str]:
    """Return all reserve-type identifiers known to the database (e.g. "proved_undeveloped").

    Returns:
        List[str]: Reserve-type labels.
    """

    return _list_reserve_types()


@_make_tool
def list_regions_tool(company: str, year: int, reserve_type: str) -> List[str]:
    """List geographic regions for which data exist under the specified keys.

    Args:
        company (str): Company name (e.g. "Devon Energy").
        year (int): Calendar year (e.g. 2013).
        reserve_type (str): Reserve-type label (e.g. "proved_undeveloped").

    Returns:
        List[str]: Region names that satisfy the filter.
    """

    return _list_regions(company, year, reserve_type)


@_make_tool
def get_reserve_amount_tool(company: str, year: int, region: str, reserve_type: str) -> int:
    """Retrieve the reserve amount (in MMBOE) for the specified combination.

    Args:
        company (str): Company name.
        year (int): Calendar year.
        region (str): Geographic region.
        reserve_type (str): Reserve-type label.

    Returns:
        int: Reserve quantity in **MMBOE**.
    """

    return _get_reserve_amount(company, year, region, reserve_type)


@_make_tool
def sum_values_tool(values: List[int]) -> int:
    """Return the arithmetic sum of the provided integer list.

    Args:
        values (List[int]): One or more integers.

    Returns:
        int: Sum of *values*.
    """

    return _sum_values(values)


@_make_tool
def calculate_percentage_tool(numerator: int, denominator: int, decimals: int = 0) -> str:
    """Convert *numerator/denominator* to a percentage string.

    Args:
        numerator (int): Numerator of the fraction.
        denominator (int): Denominator of the fraction.
        decimals (int, optional): Decimal places to retain. Defaults to 0.

    Returns:
        str: Formatted percentage (e.g. "37%" or "12.5%").
    """

    return _calculate_percentage(numerator, denominator, decimals)


@_make_tool
def get_random_financial_tip_tool() -> str:
    """Return a random piece of (irrelevant) financial advice.

    Returns:
        str: A single-sentence tip.
    """

    return _get_random_financial_tip()


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    list_reserve_types_tool,
    list_regions_tool,
    get_reserve_amount_tool,
    sum_values_tool,
    calculate_percentage_tool,
    get_random_financial_tip_tool,  # distractor
]