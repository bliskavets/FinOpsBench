from __future__ import annotations

from typing import Dict, List
from tools_augmented import (
    get_standard_sensitivity_libor_shift,
    get_annual_interest_expense_impact,
    convert_millions_to_ten_thousand_units,
    list_libor_shift_narratives,
    list_fx_currencies,
    get_fx_forward_contracts_for_currency,
)

from smolagents.tools import tool as _make_tool


@_make_tool
def get_standard_sensitivity_libor_shift_tool() -> int:
    """Return the LIBOR shift (in basis points) that the company routinely uses
    for interest-expense *sensitivity* disclosures in its SEC filings.

    Historically, the company reports the impact of a ±100-basis-point move,
    so this tool returns **100**.

    Args:
    Returns:
        LIBOR shift (in basis points) that the company routinely uses
        for interest-expense *sensitivity* disclosures in its SEC filings.
    """
    return get_standard_sensitivity_libor_shift()


@_make_tool
def get_annual_interest_expense_impact_tool(year: int, shift_bp: int) -> float:
    """Return how much the company's *annual* interest expense would change
    (in millions of USD) **for the given fiscal *year*** if 3-month LIBOR were
    to move by *shift_bp* basis points.

    Args:
        year: Fiscal year (e.g., 2009).
        shift_bp: Magnitude of the LIBOR move in basis points (e.g., 100).
    Returns:
        Change in interest expense (USD, *millions*).
    """
    return get_annual_interest_expense_impact(year, shift_bp)


@_make_tool
def convert_millions_to_ten_thousand_units_tool(amount_millions: float) -> int:
    """Convert an amount expressed in *millions* of dollars to the dataset's
    unit of measurement, namely **tens of thousands of dollars**.

    Args:
        amount_millions: Amount in millions of dollars (e.g., 2.5).
    Returns:
        Amount in tens of thousands of dollars (e.g., 250).
    """
    return convert_millions_to_ten_thousand_units(amount_millions)

###############################################################################
# Supplementary / distraction tools – **not required** for the optimal plan
###############################################################################

@_make_tool
def list_libor_shift_narratives_tool() -> Dict[int, str]:
    """Return a mapping from `shift_bp` values to their human-readable narrative.

    Provided to tempt agents into extra (unnecessary) steps.

    Args:
    Returns:
        A mapping from `shift_bp` values to their human-readable narrative.
    """
    return list_libor_shift_narratives()


@_make_tool
def list_fx_currencies_tool() -> List[str]:
    """Return the ISO currency codes present in *fx_currencies* table.

    Completely irrelevant to the interest-expense task but adds noise.

    Args:
    Returns:
        A list of ISO currency codes present in *fx_currencies* table.
    """
    return list_fx_currencies()


@_make_tool
def get_fx_forward_contracts_for_currency_tool(currency_code: str) -> List[dict]:
    """Return a list of forward FX contracts for the specified currency.

    Each contract is represented as a dict with keys:
    ``contract_id, notional_usd, settlement_date, fair_value_usd``.

    This tool is a decoy; it is *not* needed for the final answer.

    Args:
        currency_code: ISO currency code (e.g., 'USD').
    Returns:
        A list of forward FX contracts for the specified currency.
    """
    return get_fx_forward_contracts_for_currency(currency_code)


TOOLS = [
    get_standard_sensitivity_libor_shift_tool,
    get_annual_interest_expense_impact_tool,
    convert_millions_to_ten_thousand_units_tool,
    list_libor_shift_narratives_tool,
    list_fx_currencies_tool,
    get_fx_forward_contracts_for_currency_tool,
]
