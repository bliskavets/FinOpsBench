from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific functions contained in *tools_augmented.py* as
*smolagents* tools so that they can be consumed by ``agent_runner.py``.

Each wrapper is decorated with ``@_make_tool`` which allows *smolagents* to
infer the JSON schema necessary for structured tool calling.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_espp_offering_ids_for_year,
    get_shares_purchased_in_offering,
    get_weighted_average_share_price_for_year,
    add_numbers,
    multiply_numbers,
    convert_dollars_to_millions,
    get_total_dividends_paid_in_year,
)

###############################################################################
# Primary tools – required to answer the ESPP cash-received question
###############################################################################


@_make_tool
def list_espp_offering_ids_for_year_tool(year: int) -> List[int]:
    """Return all ESPP offering identifiers for a calendar year.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).

    Returns:
        A list containing the unique *offering_id* values corresponding to the
        ESPP offering periods that started within *year*.
    """

    return list_espp_offering_ids_for_year(year)


@_make_tool
def get_shares_purchased_in_offering_tool(offering_id: int) -> int:
    """Number of shares employees purchased in a specific ESPP offering.

    Args:
        offering_id: Unique identifier that represents one ESPP six-month
            offering period.

    Returns:
        The total number of shares employees actually bought during the
        specified offering period.
    """

    return get_shares_purchased_in_offering(offering_id)


@_make_tool
def get_weighted_average_share_price_for_year_tool(year: int) -> float:
    """Weighted-average price per share (USD) paid via ESPP in *year*.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).

    Returns:
        The weighted-average purchase price per share, expressed in U.S.
        dollars, for the specified year.
    """

    return get_weighted_average_share_price_for_year(year)


@_make_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Return the arithmetic sum of *a* and *b*.

    Args:
        a: First numeric operand.
        b: Second numeric operand.

    Returns:
        The value ``a + b``.
    """

    return add_numbers(a, b)


@_make_tool
def multiply_numbers_tool(a: float, b: float) -> float:
    """Return the product of *a* and *b*.

    Args:
        a: First numeric operand.
        b: Second numeric operand.

    Returns:
        The value ``a * b``.
    """

    return multiply_numbers(a, b)


@_make_tool
def convert_dollars_to_millions_tool(amount_usd: float) -> float:
    """Convert a dollar amount into *millions* of dollars.

    Args:
        amount_usd: Monetary figure expressed in plain U.S. dollars.

    Returns:
        The same amount expressed in millions of dollars
        (i.e., ``amount_usd / 1_000_000``).
    """

    return convert_dollars_to_millions(amount_usd)


###############################################################################
# Supplementary / distraction tool – not needed for the optimal solution
###############################################################################


@_make_tool
def get_total_dividends_paid_in_year_tool(year: int) -> float:
    """Return total cash dividends (millions USD) distributed during *year*.

    This is primarily a distractor tool; it is **not required** for answering
    the ESPP question but is made available to the agent to mirror the full
    tools surface.

    Args:
        year: Four-digit calendar year.

    Returns:
        Total dividends paid in *year*, expressed in millions of U.S. dollars.
    """

    return get_total_dividends_paid_in_year(year)


###############################################################################
# Public registry consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_espp_offering_ids_for_year_tool,
    get_shares_purchased_in_offering_tool,
    get_weighted_average_share_price_for_year_tool,
    add_numbers_tool,
    multiply_numbers_tool,
    convert_dollars_to_millions_tool,
    get_total_dividends_paid_in_year_tool,
]
