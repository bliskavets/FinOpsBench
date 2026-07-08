from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the same set of callable tools that exist in *tools_augmented.py* but
wrapped with the `@_make_tool` decorator from HuggingFace's *smolagents*
library so that they can be consumed by `agent_runner.py` (or any
*smolagents* `ToolCallingAgent`).

The concrete Python callables wrapped here are:
    • resolve_asset_category
    • list_fiscal_years
    • get_securitization_amount
    • add_numbers

We also expose two *auxiliary* / *decoy* tools that are present in the
original toolset even though they are **not required** for computing the gold
answer.  They are included to keep parity with the environment and to satisfy
any potential agent exploration:
    • get_default_rate
    • list_collateralised_trades

Each wrapper has type-hints and docstrings so that *smolagents* can perform
introspection and automatically generate the JSON schema that LLMs use for
structured tool calls.
"""

from typing import List, Dict, Any, Union, Optional

from tools_augmented import (
    resolve_asset_category,
    list_fiscal_years,
    get_securitization_amount,
    add_numbers,
    get_default_rate,
    list_collateralised_trades,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – required for the optimal reasoning chain
###############################################################################


@_make_tool
def resolve_asset_category_tool(name_or_alias: str) -> str:  # noqa: D401
    """Return the *canonical* asset-category name for **name_or_alias**.

    Args:
        name_or_alias: Any recognised alias or canonical asset-class label
            (case-insensitive), e.g. "commercial mortgages", "CMBS".

    Returns:
        The canonical name exactly as stored in the database (e.g.
        "Commercial Mortgages").
    """

    return resolve_asset_category(name_or_alias)


@_make_tool
def list_fiscal_years_tool(category_identifier: str) -> List[int]:
    """List all fiscal years that have securitisation data for the asset class.

    Args:
        category_identifier: Alias or canonical name of the asset category.

    Returns:
        An ascending list of fiscal-year integers (e.g. [2012, 2013, 2014]).
    """

    return list_fiscal_years(category_identifier)


@_make_tool
def get_securitization_amount_tool(category_identifier: str, fiscal_year: int) -> int:  # noqa: E501
    """Return the securitised amount (in *millions*) for the given inputs.

    Args:
        category_identifier: Alias or canonical name of the asset class.
        fiscal_year: Four-digit fiscal year (e.g., 2013).

    Returns:
        The amount securitised in **millions**.
    """

    return get_securitization_amount(category_identifier, fiscal_year)


@_make_tool
def add_numbers_tool(numbers: List[Union[int, float]]) -> Union[int, float]:
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers: List of numeric values (ints/floats) to add together.

    Returns:
        The computed sum (int if all inputs are ints, else float).
    """

    return add_numbers(numbers)

###############################################################################
# Supplementary / distraction tools – included for completeness
###############################################################################


@_make_tool
def get_default_rate_tool(category_identifier: str, fiscal_year: int) -> float:
    """Return the default-rate percentage for the specified asset & year.

    Args:
        category_identifier: Asset-class alias or canonical name.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Default rate expressed as a float percentage (e.g., 2.35).
    """

    return get_default_rate(category_identifier, fiscal_year)


@_make_tool
def list_collateralised_trades_tool(category_identifier: str, limit: int = 10) -> List[Dict[str, Any]]:  # noqa: E501
    """Return up to *limit* random collateralised trades for **category_identifier**.

    Args:
        category_identifier: Asset-class alias or canonical name.
        limit: Maximum number of trades to return (default 10).

    Returns:
        A list of dictionaries, each representing a trade with keys like
        ``trade_date`` and ``notional_mn``.  This information is *not* needed
        for the target question and mainly serves as environmental noise.
    """

    return list_collateralised_trades(category_identifier, limit)

###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    resolve_asset_category_tool,
    list_fiscal_years_tool,
    get_securitization_amount_tool,
    add_numbers_tool,
    # Distraction tools – still exposed
    get_default_rate_tool,
    list_collateralised_trades_tool,
]
