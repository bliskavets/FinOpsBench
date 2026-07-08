from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the *actual* helper functions implemented in
``tools_augmented.py`` as JSON-serialisable *tools* for the **smolagents**
framework.  Each public wrapper is decorated with ``@_make_tool`` so that
smolagents can automatically derive the JSON schema and route calls from the
LLM to the underlying Python implementation.

The wrappers are intentionally *very* thin – they simply forward the received
arguments to the corresponding function in ``tools_augmented`` – but they all
contain explicit docstrings describing every parameter and the return type, as
required by smolagents’ schema generator.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_years,
    list_categories_for_year,
    get_amount_kusd,
    convert_kusd_to_musd,
    get_debt_amount_musd,
    get_short_term_borrowings_musd,
    get_total_debt_musd,
    get_fx_rate,
)

###############################################################################
# Core task-relevant tools
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which *any* debt entry exists.

    Returns:
        List[int]: Sorted list of fiscal-year integers (e.g., ``[2018, 2019]``).
    """

    return list_available_years()


@_make_tool
def list_categories_for_year_tool(year: int) -> List[str]:
    """List every debt-category name that has an entry for the supplied year.

    Args:
        year (int): Fiscal year of interest (e.g., ``2019``).

    Returns:
        List[str]: Alphabetically-sorted list of category names.
    """

    return list_categories_for_year(year)


@_make_tool
def get_amount_kusd_tool(year: int, category: str) -> int:
    """Retrieve the amount **in thousands of USD (kUSD)** for a category/year.

    Args:
        year (int): Fiscal year, such as ``2019``.
        category (str): Exact debt-category name, e.g. ``"total debt"``.

    Returns:
        int: Monetary amount expressed in *thousands* of USD.
    """

    return get_amount_kusd(year, category)


@_make_tool
def convert_kusd_to_musd_tool(amount_kusd: int) -> float:
    """Convert a value from *thousands* of USD to *millions* of USD.

    Args:
        amount_kusd (int): Amount in thousands of USD (kUSD).

    Returns:
        float: Same value in millions of USD (mUSD).
    """

    return convert_kusd_to_musd(amount_kusd)


@_make_tool
def get_debt_amount_musd_tool(year: int, category: str) -> float:
    """Return the debt amount directly in *millions* of USD (mUSD).

    Args:
        year (int): Fiscal year (e.g., ``2019``).
        category (str): Debt-category name.

    Returns:
        float: Monetary amount in millions of USD.
    """

    return get_debt_amount_musd(year, category)


@_make_tool
def get_short_term_borrowings_musd_tool(year: int) -> float:
    """Shortcut for the «short-term borrowings» amount expressed in mUSD.

    Args:
        year (int): Fiscal year (e.g., ``2019``).

    Returns:
        float: Short-term borrowings in millions of USD.
    """

    return get_short_term_borrowings_musd(year)


@_make_tool
def get_total_debt_musd_tool(year: int) -> float:
    """Shortcut for the «total debt» amount expressed in mUSD.

    Args:
        year (int): Fiscal year (e.g., ``2019``).

    Returns:
        float: Total debt in millions of USD.
    """

    return get_total_debt_musd(year)

###############################################################################
# Distraction / ancillary tool – not required for the optimal plan
###############################################################################


@_make_tool
def get_fx_rate_tool(date: str, from_ccy: str = "USD", to_ccy: str = "EUR") -> float:
    """Return a historical spot FX rate.  Primarily included as noise.

    Args:
        date (str): ISO-formatted date (YYYY-MM-DD).
        from_ccy (str, optional): Base currency code. Defaults to ``"USD"``.
        to_ccy (str, optional): Quote currency code. Defaults to ``"EUR"``.

    Returns:
        float: Spot FX rate (quote-currency units per one base-currency unit).
    """

    return get_fx_rate(date, from_ccy, to_ccy)


###############################################################################
# Registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_available_years_tool,
    list_categories_for_year_tool,
    get_amount_kusd_tool,
    convert_kusd_to_musd_tool,
    get_debt_amount_musd_tool,
    get_short_term_borrowings_musd_tool,
    get_total_debt_musd_tool,
    get_fx_rate_tool,
]
