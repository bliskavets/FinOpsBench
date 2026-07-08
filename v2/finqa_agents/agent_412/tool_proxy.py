from __future__ import annotations

"""tool_proxy.py – Exposes the finance-domain helpers from tools_augmented.py
as *smolagents* tools.

Every wrapper is decorated with `@smolagents.tools.tool` which asks the
library to introspect the function signature *and* its docstring to build a
JSON schema.  Therefore **each argument must be explicitly documented** in the
"Args:" section and the return value in the "Returns:" section – otherwise an
exception is raised at import-time.

The list `TOOLS` (exported at the bottom) is imported by agent_runner.py and
contains every tool that the agent will have access to.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_instruments_by_rate_type as _list_instruments_by_rate_type,
    list_instruments_maturing_in as _list_instruments_maturing_in,
    get_payment_for_instrument_year as _get_payment_for_instrument_year,
    aggregate_payments as _aggregate_payments,
    sum_amounts as _sum_amounts,
    compute_ratio as _compute_ratio,
    list_fixed_rate_instruments as _list_fixed_rate_instruments,
    get_average_payment_for_instrument as _get_average_payment_for_instrument,
)

###############################################################################
# Core, task-relevant tools
###############################################################################


@_make_tool
def list_instruments_by_rate_type_tool(rate_type: str) -> List[str]:
    """Return the instrument codes whose *rate_type* equals **rate_type**.

    Args:
        rate_type: Interest-rate category such as "floating", "fixed" or "zero".

    Returns:
        A lexicographically sorted list of matching instrument codes.
    """

    return _list_instruments_by_rate_type(rate_type)


@_make_tool
def list_instruments_maturing_in_tool(year: int) -> List[str]:
    """Return the instrument codes that mature in **year**.

    Args:
        year: Four-digit calendar year (e.g. 2016).

    Returns:
        A list of instrument codes whose *maturity_year* equals *year*.
    """

    return _list_instruments_maturing_in(year)


@_make_tool
def get_payment_for_instrument_year_tool(instrument_code: str, year: int) -> float:
    """Return the scheduled payment for one instrument in one year.

    Args:
        instrument_code: Unique identifier of the debt instrument (e.g. "FRN2016").
        year: Calendar year whose payment is requested.

    Returns:
        Payment amount (in **millions USD**) for *instrument_code* in *year*.
    """

    return _get_payment_for_instrument_year(instrument_code, year)


@_make_tool
def aggregate_payments_tool(instrument_codes: List[str], year: int) -> float:
    """Aggregate scheduled payments for several instruments in a single year.

    Args:
        instrument_codes: List of instrument identifiers to include in the sum.
        year: Calendar year over which to aggregate.

    Returns:
        Total payment amount (millions USD).  Returns **0.0** if none exist.
    """

    return _aggregate_payments(instrument_codes, year)


@_make_tool
def sum_amounts_tool(amount_list: List[float]) -> float:
    """Return the arithmetic sum of numeric values.

    Args:
        amount_list: Sequence of numeric values (ints or floats).

    Returns:
        The numeric sum as a float.
    """

    return _sum_amounts(amount_list)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator* rounded to two decimals.

    Args:
        numerator: Value to place in the numerator of the fraction.
        denominator: Value to place in the denominator (must be non-zero).

    Returns:
        The ratio rounded to two decimal places.
    """

    return _compute_ratio(numerator, denominator)

###############################################################################
# Supplementary / distraction tools (not required for the optimal path)
###############################################################################


@_make_tool
def list_fixed_rate_instruments_tool() -> List[str]:
    """Return all instrument codes whose *rate_type* is exactly "fixed".

    Args:
    Returns:
        A list of fixed-rate instrument codes.
    """

    return _list_fixed_rate_instruments()


@_make_tool
def get_average_payment_for_instrument_tool(instrument_code: str) -> float:
    """Return the mean scheduled payment for **instrument_code** across years.

    Args:
        instrument_code: Debt-instrument identifier (e.g. "BOND20A").

    Returns:
        Mean payment amount (millions USD) across all years in the payment
        schedule for the supplied instrument.
    """

    return _get_average_payment_for_instrument(instrument_code)


###############################################################################
# Public aggregation – imported by agent_runner.py
###############################################################################

TOOLS = [
    list_instruments_by_rate_type_tool,
    list_instruments_maturing_in_tool,
    get_payment_for_instrument_year_tool,
    aggregate_payments_tool,
    sum_amounts_tool,
    compute_ratio_tool,
    list_fixed_rate_instruments_tool,
    get_average_payment_for_instrument_tool,
]
