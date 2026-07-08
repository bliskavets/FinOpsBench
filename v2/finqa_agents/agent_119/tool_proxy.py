from __future__ import annotations

"""tool_proxy.py – glue-layer that exposes every primitive found in
`tools_augmented.py` as a *smolagents* Tool object.

agent_runner.py expects a **TOOLS** list containing these wrapped callables so
that it can build a ToolCallingAgent without being coupled to the low-level
module that implements the business logic.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# Underlying domain functions – *NOT* tool objects yet
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_expense_type_id,
    get_functional_currency,
    get_historical_expense_millions_usd,
    get_forecast_expense_thousands_local,
    get_fx_rate_to_usd,
    convert_thousands_to_millions,
    convert_local_to_usd,
    calculate_growth_rate,
    get_quarterly_forecast_thousands_local,
    get_headcount,
)

# ---------------------------------------------------------------------------
# smolagents decorator that converts a plain Python callable into a Tool
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore – provided in eval env

###############################################################################
#                       Core (task-relevant) tool wrappers                    #
###############################################################################

@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal **company_id** corresponding to a company name.

    Args:
        company_name: Exact textual name of the company (e.g., "Analog Devices").

    Returns:
        Integer identifier used inside the database.
    """
    return get_company_id(company_name)


@_make_tool
def get_expense_type_id_tool(expense_name: str) -> int:
    """Return the **expense_type_id** that matches a human-readable label.

    Args:
        expense_name: Expense label such as "Amortization – Intangibles".

    Returns:
        Integer identifier for the expense category.
    """
    return get_expense_type_id(expense_name)


@_make_tool
def get_functional_currency_tool(company_id: int) -> str:
    """Fetch the functional (local) currency code for a given company.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        ISO-3 currency code (e.g., "USD", "EUR").
    """
    return get_functional_currency(company_id)


@_make_tool
def get_historical_expense_millions_usd_tool(
    company_id: int, fiscal_year: int, expense_type_id: int
) -> float:
    """Retrieve a **historical** expense amount (millions, USD).

    Args:
        company_id: Internal company identifier.
        fiscal_year: Fiscal year (e.g., 2009).
        expense_type_id: Expense category identifier.

    Returns:
        Expense value expressed in *millions* of USD.
    """
    return get_historical_expense_millions_usd(company_id, fiscal_year, expense_type_id)


@_make_tool
def get_forecast_expense_thousands_local_tool(
    company_id: int, fiscal_year: int, expense_type_id: int
) -> int:
    """Retrieve a **forecast** expense amount (thousands, local currency).

    Args:
        company_id: Internal company identifier.
        fiscal_year: Fiscal year for the forecast (e.g., 2010).
        expense_type_id: Expense category identifier.

    Returns:
        Forecast amount expressed in thousands of the company's functional currency.
    """
    return get_forecast_expense_thousands_local(company_id, fiscal_year, expense_type_id)


@_make_tool
def get_fx_rate_to_usd_tool(currency_code: str, year: int) -> float:
    """Return the FX rate converting **1 unit** of the currency into USD.

    Args:
        currency_code: ISO-3 currency code (e.g., "USD").
        year: Calendar year for which the rate applies.

    Returns:
        Spot FX rate (float).
    """
    return get_fx_rate_to_usd(currency_code, year)


@_make_tool
def convert_thousands_to_millions_tool(amount_thousands: int) -> float:
    """Convert a numeric amount from **thousands** to **millions**.

    Args:
        amount_thousands: Monetary amount expressed in thousands.

    Returns:
        Same amount expressed in millions.
    """
    return convert_thousands_to_millions(amount_thousands)


@_make_tool
def convert_local_to_usd_tool(amount_local: float, fx_rate_to_usd: float) -> float:
    """Convert a local-currency amount into USD using the provided FX rate.

    Args:
        amount_local: Monetary value in local currency units.
        fx_rate_to_usd: Conversion rate (1 local unit → ? USD).

    Returns:
        Equivalent amount denominated in USD.
    """
    return convert_local_to_usd(amount_local, fx_rate_to_usd)


@_make_tool
def calculate_growth_rate_tool(prev_amount: float, next_amount: float) -> float:
    """Compute the percentage growth (or decline) from *prev_amount* to *next_amount*.

    Args:
        prev_amount: Baseline value.
        next_amount: Subsequent value.

    Returns:
        Percentage change. Negative result ⇒ decline.
    """
    return calculate_growth_rate(prev_amount, next_amount)

###############################################################################
#                          Distraction / noise tool wrappers                  #
###############################################################################

@_make_tool
def get_quarterly_forecast_thousands_local_tool(
    company_id: int, fiscal_qtr: str, expense_type_id: int
) -> Optional[int]:
    """Return a quarterly forecast (thousands, local currency). *Irrelevant to main task.*

    Args:
        company_id: Internal identifier of the company.
        fiscal_qtr: Quarter identifier like "2020Q1".
        expense_type_id: Expense category identifier.

    Returns:
        Forecast amount in thousands, or `None` if unavailable.
    """
    return get_quarterly_forecast_thousands_local(company_id, fiscal_qtr, expense_type_id)


@_make_tool
def get_headcount_tool(company_id: int, region: str, year: int) -> Optional[int]:
    """Return headcount figures by region and year. *Not required for amortization task.*

    Args:
        company_id: Internal company identifier.
        region: Geographic region (e.g., "Americas").
        year: Calendar year.

    Returns:
        Headcount (int) or `None` if data does not exist.
    """
    return get_headcount(company_id, region, year)

# ---------------------------------------------------------------------------
# Public list of tool objects expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS: List = [
    # Core tools necessary for the optimal reasoning chain
    get_company_id_tool,
    get_expense_type_id_tool,
    get_functional_currency_tool,
    get_historical_expense_millions_usd_tool,
    get_forecast_expense_thousands_local_tool,
    get_fx_rate_to_usd_tool,
    convert_thousands_to_millions_tool,
    convert_local_to_usd_tool,
    calculate_growth_rate_tool,
    # Supplementary / distraction tools
    get_quarterly_forecast_thousands_local_tool,
    get_headcount_tool,
]
