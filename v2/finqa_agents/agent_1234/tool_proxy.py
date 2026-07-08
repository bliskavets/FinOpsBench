from __future__ import annotations

"""tool_proxy.py
-----------------
Adapter layer that exposes the domain-specific helpers implemented in
*tools_augmented.py* as **smolagents** compatible tools.  Every public
function below is decorated with ``@_make_tool`` so that the
`ToolCallingAgent` in *agent_runner.py* can use it.

The underlying business logic lives in *tools_augmented.py* – this module
contains nothing but thin wrappers that forward the call and provide
parseable Google-style docstrings (required by smolagents for automatic JSON
schema generation).
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    calculate_difference,
    get_balances_for_year,
    get_year_end_balance,
    list_all_years,
    magnitude,
    sum_annual_transactions,
)

###############################################################################
# Core tools – *needed* for the optimal reasoning chain
###############################################################################


@_make_tool
def get_year_end_balance_tool(year: int) -> int:  # noqa: D401
    """Return the unrecognised-tax-benefit balance at 31-December of *year*.

    Args:
        year: Fiscal year for which the year-end balance is requested
            (e.g. ``2008``).

    Returns:
        Absolute balance in **millions of USD** recorded on 31-December of the
        specified year.
    """

    return get_year_end_balance(year)


@_make_tool
def calculate_difference_tool(amount1: int, amount2: int) -> int:  # noqa: D401
    """Compute ``amount1 − amount2``.

    Args:
        amount1: Minuend value (the first amount).
        amount2: Subtrahend value (the second amount that will be subtracted).

    Returns:
        Signed arithmetic difference.  The result may be negative.
    """

    return calculate_difference(amount1, amount2)


@_make_tool
def magnitude_tool(value: int) -> int:  # noqa: D401
    """Return the absolute magnitude of *value* (i.e. ``abs(value)``).

    Args:
        value: Integer whose absolute value is desired.

    Returns:
        Non-negative integer equal to ``abs(value)``.
    """

    return magnitude(value)

###############################################################################
# Auxiliary / discovery tools – not required for the shortest solution path
###############################################################################


@_make_tool
def list_all_years_tool() -> List[int]:  # noqa: D401
    """List every fiscal year present in the synthetic database.

    Args:
    Returns:
        Sorted list of fiscal years available (integers).
    """

    return list_all_years()


@_make_tool
def get_balances_for_year_tool(year: int) -> Dict[str, int]:  # noqa: D401
    """Return all recorded balance stages for the supplied *year*.

    Args:
        year: Fiscal year whose balances should be retrieved.

    Returns:
        Mapping of ``stage → amount_millions`` for the given year.
    """

    return get_balances_for_year(year)


@_make_tool
def sum_annual_transactions_tool(year: int) -> int:  # noqa: D401
    """Aggregate all signed unrecognised-tax-benefit transactions for *year*.

    Args:
        year: Fiscal year whose transaction movements will be summed.

    Returns:
        Net signed total of transaction amounts (in millions of USD).
    """

    return sum_annual_transactions(year)

###############################################################################
# Master list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    get_year_end_balance_tool,
    calculate_difference_tool,
    magnitude_tool,
    list_all_years_tool,
    get_balances_for_year_tool,
    sum_annual_transactions_tool,
]
