from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin shim that exposes the domain-specific helper functions contained in
`tools_augmented.py` as *smolagents* tools so that `agent_runner.py` can import
and utilise them.

Each function below is a very small wrapper around the real implementation in
`tools_augmented.py`.  The only purpose of the wrapper is to attach the
`@smolagents.tools.tool` decorator which registers the function (and, via its
rich docstring, the JSON schema) with *smolagents*.

Nothing in this file performs any business logic – that all lives in
`tools_augmented.py` – so the wrappers simply pass through their arguments and
return values unchanged.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_company_id,
    list_all_companies,
    get_dividend_amount,
    list_dividend_years,
    compute_percentage_change,
    get_fx_rate,
    get_market_index_value,
)

###############################################################################
#                           ── Wrapped tool functions ──                     #
###############################################################################

@_make_tool
def lookup_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier for a company.

    Args:
        company_name: The *human-readable* company name exactly as it appears
            in the narrative (e.g. "Celanese Corporation").

    Returns:
        The database primary-key (integer) that uniquely identifies the
        requested company.
    """
    return lookup_company_id(company_name)


@_make_tool
def list_all_companies_tool() -> List[str]:
    """List every company stored in the synthetic database.

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_all_companies()


@_make_tool
def get_dividend_amount_tool(company_id: int, year: int, dividend_type: str = "cash") -> float:
    """Fetch the dividend amount (USD millions) a company received in a year.

    Args:
        company_id: Internal numeric identifier obtained via
            ``lookup_company_id_tool``.
        year: Fiscal year for which to retrieve the dividend (e.g. 2010).
        dividend_type: Category of dividend ("cash", "stock", etc.). Defaults
            to "cash".

    Returns:
        Dividend amount expressed in *millions of USD*.
    """
    return get_dividend_amount(company_id, year, dividend_type)


@_make_tool
def list_dividend_years_tool(company_id: int, dividend_type: str = "cash") -> List[int]:
    """Return the years in which a company reports a given dividend type.

    Args:
        company_id: Internal numeric identifier for the company.
        dividend_type: Dividend category to filter on (defaults to "cash").

    Returns:
        A sorted list of fiscal-year integers.
    """
    return list_dividend_years(company_id, dividend_type)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline quantity.
        new_value: Updated quantity.

    Returns:
        Percentage change calculated as ``(new − old) / old * 100``.
    """
    return compute_percentage_change(old_value, new_value)


# ------------------------------ Distractor tools --------------------------- #

@_make_tool
def get_fx_rate_tool(year: int, currency_code: str = "EUR") -> float:
    """Retrieve a foreign-exchange rate (currency → USD) for the given year.

    Args:
        year: Calendar year (e.g., 2012).
        currency_code: ISO currency code (default "EUR").

    Returns:
        The FX rate expressed as *currency units per USD*.
    """
    return get_fx_rate(year, currency_code)


@_make_tool
def get_market_index_value_tool(index_name: str, year: int) -> float:
    """Return the synthetic value for a market index in a certain year.

    Args:
        index_name: Name of the market index (e.g., "S&P 500").
        year: Calendar year.

    Returns:
        Index level as a float.  This tool is a distraction for agents.
    """
    return get_market_index_value(index_name, year)


###############################################################################
#                               ── TOOLS list ──                             #
###############################################################################

TOOLS = [
    lookup_company_id_tool,
    list_all_companies_tool,
    get_dividend_amount_tool,
    list_dividend_years_tool,
    compute_percentage_change_tool,
    get_fx_rate_tool,
    get_market_index_value_tool,
]
