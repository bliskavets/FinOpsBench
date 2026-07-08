from __future__ import annotations

"""
tool_proxy.py
~~~~~~~~~~~~~
Expose the same helpers that exist in tools_augmented.py as *smolagents* JSON
schema–aware tools so that agent_runner.py can import them and build a
ToolCallingAgent.

The job of this thin proxy layer is to:
1.  Import the domain-specific helper functions from tools_augmented.py.
2.  Wrap every helper with the `@_make_tool` decorator provided by the
    *smolagents* library.  This decorator advertises the tool’s signature and
    docstring to the LLM so it can call the tool correctly.
3.  Collect all wrapped callables into the public list `TOOLS` that
    agent_runner.py expects.

No additional logic is implemented here – we simply forward the calls to the
underlying helpers.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_refineries,
    list_product_groups,
    get_product_volume,
    get_quarterly_sales_prices,
    compute_simple_average,
    get_yearly_total_volume_from_table,
    get_random_trivia,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################

@_make_tool
def list_refineries_tool() -> List[str]:
    """Return the names of all refineries stored in the synthetic database.

    Returns:
        A list of refinery names, ordered alphabetically.
    """
    return list_refineries()


@_make_tool
def list_product_groups_tool() -> List[str]:
    """Return the textual names of every refined-product group.

    Returns:
        List of product-group names (e.g. ["Gasoline", "Distillates", …]).
    """
    return list_product_groups()


@_make_tool
def get_product_volume_tool(refinery: str, product_group: str, year: int) -> int:
    """Return the average daily volume (thousand barrels/day) for a refinery & product.

    Args:
        refinery: Name of the refinery (case-sensitive, e.g. "Robinson").
        product_group: Product group (e.g. "Gasoline").
        year: Calendar year (e.g. 2008).

    Returns:
        Average daily volume expressed in thousand barrels per day (kbd).
    """
    return get_product_volume(refinery, product_group, year)


@_make_tool
def get_quarterly_sales_prices_tool(year: int) -> List[float]:
    """Fetch the four quarterly average sales prices for *year* (USD per barrel).

    Args:
        year: Calendar year (e.g. 2008).

    Returns:
        A list with exactly four floats representing Q1-Q4 prices.
    """
    return get_quarterly_sales_prices(year)


@_make_tool
def compute_simple_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers: A list of numeric values.

    Returns:
        The arithmetic mean (float).
    """
    return compute_simple_average(numbers)


@_make_tool
def get_yearly_total_volume_from_table_tool(year: int) -> int:
    """Return the pre-aggregated total refined-product volume for *year*.

    Args:
        year: Calendar year (e.g. 2008).

    Returns:
        Total volume in thousand barrels per day (kbd).
    """
    return get_yearly_total_volume_from_table(year)


@_make_tool
def get_random_trivia_tool() -> str:
    """Return a random piece of refinery-related trivia (irrelevant to the task)."""
    return get_random_trivia()

###############################################################################
#                               Public export                                 #
###############################################################################

TOOLS = [
    list_refineries_tool,
    list_product_groups_tool,
    get_product_volume_tool,
    get_quarterly_sales_prices_tool,
    compute_simple_average_tool,
    get_yearly_total_volume_from_table_tool,
    get_random_trivia_tool,
]
