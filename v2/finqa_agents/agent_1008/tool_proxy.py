from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes exactly the same finance-domain tools that exist in
``tools_augmented.py`` but in the *format* expected by HuggingFace’s
*smolagents* library.  Each helper from ``tools_augmented`` is wrapped with
the ``@_make_tool`` decorator so that the agent can discover its JSON schema
at run-time.  The list ``TOOLS`` contains the decorated callables and is
imported by ``agent_runner.py``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_quarterly_share_based_compensation,
    list_quarters_with_sbc,
    get_annual_share_based_compensation,
    get_headcount,
    get_rnd_spend,
    get_stock_price,
)

###############################################################################
# Primary analytical tools
###############################################################################


@_make_tool
def get_quarterly_share_based_compensation_tool(
    year: int,
    quarter: int,
    tax_status: str = "net",
) -> float:
    """Return share-based-compensation expense for **one quarter**.

    Args:
        year: Fiscal year (e.g. 2012).
        quarter: Quarter number (1-4).
        tax_status: Either ``"net"`` for net-of-tax amounts or ``"pre"`` for
            pre-tax amounts.
    Returns:
        SBC amount in **millions of US dollars**.
    """
    return get_quarterly_share_based_compensation(year, quarter, tax_status=tax_status)


@_make_tool
def list_quarters_with_sbc_tool(
    year: int,
    tax_status: str = "net",
) -> List[Tuple[int, float]]:
    """List every quarter’s SBC amount for the given year.

    Args:
        year: Fiscal year (e.g. 2011).
        tax_status: ``"net"`` or ``"pre"``.
    Returns:
        ``[(quarter, amount), …]`` where *amount* is in millions USD.
    """
    return list_quarters_with_sbc(year, tax_status=tax_status)


@_make_tool
def get_annual_share_based_compensation_tool(
    year: int,
    tax_status: str = "net",
) -> float:
    """Return the **annual** SBC total that has already been aggregated.

    Args:
        year: Fiscal year.
        tax_status: ``"net"`` or ``"pre"``.
    Returns:
        Annual SBC amount in millions USD.
    """
    return get_annual_share_based_compensation(year, tax_status=tax_status)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution but
# included to mirror the complete environment.
###############################################################################


@_make_tool
def get_headcount_tool(year: int, function: str) -> int:
    """Employee headcount for a business function (decoy).

    Args:
        year: Fiscal year.
        function: Business function, e.g. ``"R&D"``.
    Returns:
        Integer number of employees.
    """
    return get_headcount(year, function)


@_make_tool
def get_rnd_spend_tool(year: int, quarter: int) -> float:
    """Research & development spend for a quarter (decoy).

    Args:
        year: Fiscal year.
        quarter: Quarter number (1-4).
    Returns:
        Spend in millions USD.
    """
    return get_rnd_spend(year, quarter)


@_make_tool
def get_stock_price_tool(date_iso: str) -> Tuple[float, float]:
    """Opening and closing share price for a trading day (decoy).

    Args:
        date_iso: Date in ``YYYY-MM-DD`` format.
    Returns:
        Tuple ``(open_price, close_price)``.
    """
    return get_stock_price(date_iso)

###############################################################################
# Public export expected by agent_runner.py
###############################################################################

TOOLS = [
    get_quarterly_share_based_compensation_tool,
    list_quarters_with_sbc_tool,
    get_annual_share_based_compensation_tool,
    get_headcount_tool,
    get_rnd_spend_tool,
    get_stock_price_tool,
]
