from __future__ import annotations

"""Proxy module that exposes the *exact* finance-helper tools required by
agent_runner.py in a format understood by **smolagents**.

The functions themselves live in *tools_augmented.py*.  Here we simply wrap
those pure Python helpers with the ``@_make_tool`` decorator so that each is
converted into a ``smolagents.Tool`` instance.  Finally we publish the list of
all wrapped tools under the variable ``TOOLS`` which is what
*agent_runner.py* imports.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (real logic lives here)                                     
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_fiscal_years_for_company,
    get_period_end_date,
    get_cash_flow_amount,
    get_absolute_cash_flow_amount,
    compute_percentage,
    get_total_cash_flow_for_year,
    get_cash_flow_sign,
)

###############################################################################
# Wrapper functions – one per *tools_augmented* helper                        #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[Dict[str, str]]:  # noqa: D401
    """Return every company's ticker symbol and full legal name.

    Returns:
        A list where each element is a dict with keys ``ticker`` and ``name``.
    """

    return list_all_companies()


@_make_tool
def get_fiscal_years_for_company_tool(ticker: str) -> List[int]:
    """List fiscal years available for a given company.

    Args:
        ticker: The company's ticker symbol (e.g. ``"TCO"``).

    Returns:
        An ordered list of fiscal years such as ``[2015, 2016, 2017]``.
    """

    return get_fiscal_years_for_company(ticker)


@_make_tool
def get_period_end_date_tool(ticker: str, year: int) -> str:
    """Return the ISO date string that marks the end of a company's fiscal year.

    Args:
        ticker: The company's ticker symbol.
        year:   Fiscal year (calendar year), e.g. ``2017``.

    Returns:
        ISO-formatted date string such as ``"2017-12-31"``.
    """

    return get_period_end_date(ticker, year)


@_make_tool
def get_cash_flow_amount_tool(ticker: str, year: int, category: str) -> float:
    """Retrieve the *signed* cash-flow amount for a given category.

    Args:
        ticker:   Company ticker symbol.
        year:     Fiscal year (integer).
        category: One of ``"operating"``, ``"investing"`` or ``"financing"``.

    Returns:
        Cash-flow figure expressed in millions USD (positive = inflow,
        negative = outflow).
    """

    return get_cash_flow_amount(ticker, year, category)  # type: ignore[arg-type]


@_make_tool
def get_absolute_cash_flow_amount_tool(ticker: str, year: int, category: str) -> float:
    """Return the *absolute* value (always ≥0) of the specified cash-flow.

    Args:
        ticker:   Company ticker symbol.
        year:     Fiscal year.
        category: Cash-flow category (``"operating"``, ``"investing"`` or
                   ``"financing"``).

    Returns:
        Magnitude of the cash-flow in millions USD.
    """

    return get_absolute_cash_flow_amount(ticker, year, category)  # type: ignore[arg-type]


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute a formatted percentage string (numerator / denominator × 100).

    Args:
        numerator:   Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
        decimals:    Number of decimal places (default ``1``).

    Returns:
        Percentage rendered as a string, e.g. ``"71.3%"``.
    """

    return compute_percentage(numerator, denominator, decimals)


@_make_tool
def get_total_cash_flow_for_year_tool(ticker: str, year: int) -> float:
    """Sum all three primary cash-flow categories for a company and year.

    Args:
        ticker: Company ticker symbol.
        year:   Fiscal year.

    Returns:
        Combined cash-flow (operating + investing + financing) in millions USD.
    """

    return get_total_cash_flow_for_year(ticker, year)


@_make_tool
def get_cash_flow_sign_tool(ticker: str, year: int, category: str) -> str:
    """Describe the sign of a cash-flow amount as text.

    Args:
        ticker:   Company ticker symbol.
        year:     Fiscal year.
        category: Cash-flow category.

    Returns:
        One of ``"positive"``, ``"negative"`` or ``"zero"``.
    """

    return get_cash_flow_sign(ticker, year, category)


###############################################################################
# Public registry                                                             #
###############################################################################

TOOLS = [
    list_all_companies_tool,
    get_fiscal_years_for_company_tool,
    get_period_end_date_tool,
    get_cash_flow_amount_tool,
    get_absolute_cash_flow_amount_tool,
    compute_percentage_tool,
    get_total_cash_flow_for_year_tool,
    get_cash_flow_sign_tool,
]
