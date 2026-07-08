from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose those helper functions defined in *tools_augmented.py* as
`smolagents` tools so that `agent_runner.py` can import a single symbol –
`TOOLS` – and receive a ready-to-use list of callable tool objects.

IMPORTANT:  The `@tool` decorator found in *smolagents* validates a function’s
Google-style docstring and **requires** that every parameter listed in the
signature be documented in an `Args:` section (or similar).  A missing
parameter description triggers a `DocstringParsingException`, which is exactly
what happened for `get_cash_dividend_payments_tool` in the previous attempt.

This version adds complete docstrings for *all* wrapped functions so that the
JSON schema can be generated without error.
"""

from typing import List, Dict, Set  # noqa: F401 – imported for type hints only

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_ventures,
    list_dividend_years_for_venture,
    get_cash_dividend_payments,
    sum_values,
    calculate_percentage_growth,
    list_payment_types,  # distraction / not required for optimal path
    get_exchange_rate,   # distraction / not required for optimal path
)

###############################################################################
# Core tools – directly relevant to the target question
###############################################################################


@_make_tool
def list_ventures_tool() -> List[str]:
    """Return every venture name contained in the finance database.

    Returns:
        A list of venture names (strings) sorted alphabetically.
    """

    return list_ventures()


@_make_tool
def list_dividend_years_for_venture_tool(
    venture_name: str,
    *,
    payment_type: str = "cash",
) -> List[int]:
    """List fiscal years in which *venture_name* issued *payment_type* dividends.

    Args:
        venture_name: Exact venture name as stored in the DB (case-sensitive).
        payment_type: Dividend payment type to filter on (default ``"cash"``).

    Returns:
        A sorted list of integer years in ascending order.  If the venture does
        not exist or no matching rows are found, an empty list is returned.
    """

    return list_dividend_years_for_venture(venture_name, payment_type)


@_make_tool
def get_cash_dividend_payments_tool(venture_name: str, year: int) -> List[float]:
    """Retrieve **all** cash-dividend payments for a venture in a given year.

    Args:
        venture_name: Name of the venture whose dividend payments you want to
            retrieve (e.g. ``"China Acetate Ventures"``).
        year: Fiscal year of interest (e.g. ``2010``).

    Returns:
        A list of floats – each element represents one individual cash-dividend
        payment in *millions of USD*.
    """

    return get_cash_dividend_payments(venture_name, year)


@_make_tool
def sum_values_tool(numbers: List[float]) -> float:  # noqa: D401
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers: A list of numeric values to be added together.

    Returns:
        The total of the provided numbers as a float.
    """

    return sum_values(numbers)


@_make_tool
def calculate_percentage_growth_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage growth from *old_value* to *new_value*.

    Args:
        old_value: The earlier numeric value (denominator of the growth rate).
        new_value: The later numeric value (numerator minus denominator part).

    Returns:
        Growth expressed as a float percentage, *not* formatted with a "%".
    """

    return calculate_percentage_growth(old_value, new_value)

###############################################################################
# Supplementary / distraction tools – not required for the optimal reasoning
###############################################################################


@_make_tool
def list_payment_types_tool(venture_name: str, year: int) -> List[str]:
    """Return all dividend *payment types* a venture issued in a given year.

    Args:
        venture_name: Name of the venture.
        year: Fiscal year.

    Returns:
        A sorted list of distinct payment-type strings such as
        ``["cash", "stock"]``.
    """

    return sorted(list_payment_types(venture_name, year))


@_make_tool
def get_exchange_rate_tool(year: int, currency: str) -> float:
    """Return the USD exchange-rate for *currency* during *year* (decoy).

    Args:
        year: Fiscal year (e.g. ``2010``).
        currency: ISO currency code (e.g. ``"EUR"``).

    Returns:
        The exchange rate expressed as float USD per one unit of the currency.
    """

    return get_exchange_rate(year, currency)

###############################################################################
# Public registry expected by agent_runner.py
###############################################################################

TOOLS = [
    list_ventures_tool,
    list_dividend_years_for_venture_tool,
    get_cash_dividend_payments_tool,
    sum_values_tool,
    calculate_percentage_growth_tool,
    # ––––– noise / decoys –––––
    list_payment_types_tool,
    get_exchange_rate_tool,
]
