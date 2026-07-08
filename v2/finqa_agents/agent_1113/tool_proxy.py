from __future__ import annotations

"""A thin proxy exposing the *tools_augmented.py* helpers to **smolagents**.

The **agent_runner.py** script expects to import a variable called ``TOOLS`` – a
list containing *smolagents-compatible* tool callables.  Here we simply wrap
all the public helpers from *tools_augmented.py* with the ``@tool`` decorator,
add human-readable type-hinted docstrings and then collect the wrappers in the
``TOOLS`` list.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific primitives coming from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_properties,
    get_property_carrying_amount,
    list_aro_components,
    get_aro_component_amount,
    convert_thousand_to_million,
    convert_million_to_thousand,
    calculate_percentage,
    get_average_commodity_price,
    list_equity_transactions,
)

###############################################################################
#                      Wrap every useful primitive                            #
###############################################################################

@_make_tool
def search_properties_tool(keyword: str) -> List[Tuple[int, str]]:  # noqa: D401
    """Find properties whose *description* contains ``keyword``.

    Args:
        keyword: Case-insensitive substring to search for.

    Returns:
        A list of tuples ``(property_id, description)`` sorted by ``property_id``.
    """
    return search_properties(keyword)


@_make_tool
def get_property_carrying_amount_tool(property_id: int, year: int) -> Optional[float]:  # noqa: D401
    """Return the carrying amount (million USD) for a given property & year.

    Args:
        property_id: Identifier obtained via ``search_properties_tool``.
        year: Fiscal year (e.g., ``2017``).

    Returns:
        Carrying amount in *million USD* or ``None`` if not available.
    """
    return get_property_carrying_amount(property_id, year)


@_make_tool
def list_aro_components_tool(year: int) -> List[str]:  # noqa: D401
    """List all component names of the ARO roll-forward for ``year``.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of component names such as ``"carrying_amount_at_beginning"``.
    """
    return list_aro_components(year)


@_make_tool
def get_aro_component_amount_tool(year: int, component: str) -> Optional[float]:  # noqa: D401
    """Fetch the amount (thousand USD) for a specific ARO component & year.

    Args:
        year: Fiscal year (e.g., ``2017``).
        component: Component name returned by ``list_aro_components_tool``.

    Returns:
        Amount expressed in *thousand USD* or ``None`` if missing.
    """
    return get_aro_component_amount(year, component)


@_make_tool
def convert_thousand_to_million_tool(value_thousand: float) -> float:  # noqa: D401
    """Convert thousands of USD to millions of USD.

    Args:
        value_thousand: Monetary value in *thousand USD*.

    Returns:
        The same value expressed in *million USD*.
    """
    return convert_thousand_to_million(value_thousand)


@_make_tool
def convert_million_to_thousand_tool(value_million: float) -> float:  # noqa: D401
    """Convert millions of USD to thousands of USD.

    Args:
        value_million: Monetary value in *million USD*.

    Returns:
        The same value expressed in *thousand USD*.
    """
    return convert_million_to_thousand(value_million)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:  # noqa: D401
    """Compute ``part / whole`` as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator (must be non-zero).
        precision: Number of decimal places (default = 2).

    Returns:
        Formatted percentage, e.g. ``"41.73%"``.
    """
    return calculate_percentage(part, whole, precision)


# ---------------------------------------------------------------------------
# Distractor / noise helpers – not required for the optimal plan, but we      
# expose them so that the tool list perfectly mirrors *tools_augmented.py*.   
# ---------------------------------------------------------------------------

@_make_tool
def get_average_commodity_price_tool(year: int, commodity: str) -> Optional[float]:  # noqa: D401
    """Return a synthetic average price for a commodity and year.

    Args:
        year: Fiscal year.
        commodity: Commodity name (e.g., ``"oil"``).

    Returns:
        Average price (float) or ``None`` if missing. *Mostly irrelevant.*
    """
    return get_average_commodity_price(year, commodity)


@_make_tool
def list_equity_transactions_tool(min_year: int = 2015, max_year: int = 2019) -> List[Tuple[int, int, int, float]]:  # noqa: D401
    """List synthetic equity transactions between ``min_year`` and ``max_year``.

    Args:
        min_year: First year (inclusive).
        max_year: Last year (inclusive).

    Returns:
        A list of tuples ``(year, shares_issued, proceeds_million)``.
    """
    return list_equity_transactions(min_year, max_year)

# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py                                   
# ---------------------------------------------------------------------------

TOOLS = [
    search_properties_tool,
    get_property_carrying_amount_tool,
    list_aro_components_tool,
    get_aro_component_amount_tool,
    convert_thousand_to_million_tool,
    convert_million_to_thousand_tool,
    calculate_percentage_tool,
    # Distractors – still exported to keep parity with tools_augmented.py
    get_average_commodity_price_tool,
    list_equity_transactions_tool,
]
