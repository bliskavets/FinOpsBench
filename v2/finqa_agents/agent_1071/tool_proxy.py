from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every helper function implemented in *tools_augmented.py* as a
smolagents-compatible tool so that `agent_runner.py` can import the list
`TOOLS` and pass it to the `ToolCallingAgent`.

The pattern follows the positive example provided in the task description:
    1.  Import the **domain** functions from *tools_augmented.py*.
    2.  Decorate a thin wrapper around each one with
        `@smolagents.tools.tool` (aliased here as `_make_tool`).
    3.  Collect the wrapper callables in the `TOOLS` list in the exact order
        we want the agent to receive them.

No additional logic is introduced – each wrapper merely forwards its
arguments and return value unmodified.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_company_tickers,
    get_company_full_name,
    list_metric_categories,
    list_metrics_for_company_year,
    get_metric_amount,
    get_total_long_term_debt,
    get_current_maturities_long_term_debt,
    get_total_outstanding_bond_principal,
)

###############################################################################
# Wrapper functions – one per underlying helper                              #
###############################################################################


@_make_tool
def list_company_tickers_tool() -> List[str]:
    """Return every ticker symbol available in the synthetic database.

    Args:
        None
    Returns:
        A list of ticker strings (e.g. ["KMP", "KM", "ABC"]).
    """

    return list_company_tickers()


@_make_tool
def get_company_full_name_tool(ticker: str) -> Optional[str]:
    """Return the full legal name corresponding to a ticker symbol.

    Args:
        ticker: Stock-style symbol identifying the company (case-insensitive).
    Returns:
        The company’s full name if the ticker exists, otherwise ``None``.
    """

    return get_company_full_name(ticker)


@_make_tool
def list_metric_categories_tool() -> List[str]:
    """List every financial metric *category code* stored in the database.

    Args:
        None
    Returns:
        A list of category code strings (e.g. ["TOTAL_LONG_TERM_DEBT", ...]).
    """

    return list_metric_categories()


@_make_tool
def list_metrics_for_company_year_tool(company_ticker: str, fiscal_year: int) -> Dict[str, float]:
    """Return a mapping *category_code → amount* for a company and fiscal year.

    Args:
        company_ticker: Company ticker symbol (e.g., "KMP").
        fiscal_year: Fiscal year of interest (e.g., 2013).
    Returns:
        Dictionary where keys are category codes and values are amounts (millions).
    """

    return list_metrics_for_company_year(company_ticker, fiscal_year)


@_make_tool
def get_metric_amount_tool(company_ticker: str, category_code: str, fiscal_year: int) -> Optional[float]:
    """Fetch a single metric amount for (company, category, year).

    Args:
        company_ticker: Ticker symbol.
        category_code:  Metric category code.
        fiscal_year:    Fiscal year.
    Returns:
        The metric amount (in millions) if present, otherwise ``None``.
    """

    return get_metric_amount(company_ticker, category_code, fiscal_year)


@_make_tool
def get_total_long_term_debt_tool(company_ticker: str, fiscal_year: int) -> Optional[float]:
    """Convenience wrapper: TOTAL_LONG_TERM_DEBT for a company & year.

    Args:
        company_ticker: Ticker symbol.
        fiscal_year:    Fiscal year.
    Returns:
        Total long-term debt (millions) or ``None`` if unavailable.
    """

    return get_total_long_term_debt(company_ticker, fiscal_year)


@_make_tool
def get_current_maturities_long_term_debt_tool(company_ticker: str, fiscal_year: int) -> Optional[float]:
    """Convenience wrapper: CURRENT_MATURITIES_LTD for a company & year.

    Args:
        company_ticker: Ticker symbol.
        fiscal_year:    Fiscal year.
    Returns:
        Current maturities of long-term debt (millions) or ``None``.
    """

    return get_current_maturities_long_term_debt(company_ticker, fiscal_year)


@_make_tool
def get_total_outstanding_bond_principal_tool(company_ticker: str) -> float:
    """Sum of principal amounts for **all** bond issues of a company.

    Args:
        company_ticker: Ticker symbol.
    Returns:
        Aggregate principal outstanding across every bond (millions).
    """

    return get_total_outstanding_bond_principal(company_ticker)


###############################################################################
# Public list consumed by `agent_runner.py`                                   #
###############################################################################

TOOLS = [
    list_company_tickers_tool,
    get_company_full_name_tool,
    list_metric_categories_tool,
    list_metrics_for_company_year_tool,
    get_metric_amount_tool,
    get_total_long_term_debt_tool,
    get_current_maturities_long_term_debt_tool,
    get_total_outstanding_bond_principal_tool,
]