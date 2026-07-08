from __future__ import annotations

"""tool_proxy.py

Expose every helper function from ``tools_augmented.py`` as a *smolagents* Tool
object so that ``agent_runner.py`` can import and use them.  The public
contract is the list ``TOOLS``.
"""

from typing import List  # noqa: F401 – used only for type hints / docstrings

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw domain helpers (not yet wrapped)                                        
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_funded_years,
    list_unfunded_years,
    list_misc_flow_types,
    get_funded_contribution,
    get_unfunded_payment,
    get_misc_cash_flow,
    add,
    percentage_increase,
)

# ---------------------------------------------------------------------------
# Decorated wrappers – each receives a rich Google-style docstring so the
# ``smolagents`` JSON-schema generator can parse argument descriptions.       
# ---------------------------------------------------------------------------


@_make_tool
def list_funded_years_tool() -> List[int]:
    """Return all calendar years for which the database stores cash
    contributions to funded pension plans.

    Returns:
        List[int]: A sorted list of integer years (e.g., ``[2011, 2012, 2013]``).
    """

    return list_funded_years()


@_make_tool
def list_unfunded_years_tool() -> List[int]:
    """Return all calendar years for which the database stores benefit
    payments for unfunded pension plans.

    Returns:
        List[int]: A sorted list of years.
    """

    return list_unfunded_years()


@_make_tool
def list_misc_flow_types_tool() -> List[str]:
    """Return the distinct cash-flow categories present in the *misc_cash_flows*
    table (mostly a distraction for the target task).

    Returns:
        List[str]: Alphabetically sorted list of flow-type strings.
    """

    return list_misc_flow_types()


@_make_tool
def get_funded_contribution_tool(year: int) -> float:
    """Return the cash contributions to funded pension plans for a given year.

    Args:
        year: Fiscal/calendar year (e.g., ``2013``).

    Returns:
        float: Contribution amount expressed in USD **millions**.
    """

    return get_funded_contribution(year)


@_make_tool
def get_unfunded_payment_tool(year: int) -> float:
    """Return the benefit payments made for unfunded pension plans in a given year.

    Args:
        year: Fiscal/calendar year (e.g., ``2012``).

    Returns:
        float: Payment amount expressed in USD **millions**.
    """

    return get_unfunded_payment(year)


@_make_tool
def get_misc_cash_flow_tool(year: int, flow_type: str) -> float:
    """Return the amount recorded in the decoy *misc_cash_flows* table.

    Args:
        year: Fiscal/calendar year.
        flow_type: Category of cash flow (e.g., ``"capital_expenditures"``).

    Returns:
        float: Amount expressed in USD **millions**.
    """

    return get_misc_cash_flow(year, flow_type)


@_make_tool
def add_tool(a: float, b: float) -> float:
    """Return the arithmetic sum of two numbers.

    Args:
        a: The first addend.
        b: The second addend.

    Returns:
        float: The result of ``a + b``.
    """

    return add(a, b)


@_make_tool
def percentage_increase_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage increase from *old_value* to *new_value*.

    Args:
        new_value: The more recent figure.
        old_value: The baseline (earlier) figure.

    Returns:
        float: Percentage increase rounded to two decimal places (e.g., ``12.34``).
    """

    return percentage_increase(new_value, old_value)


# ---------------------------------------------------------------------------
# Public export                                                              
# ---------------------------------------------------------------------------

TOOLS = [
    list_funded_years_tool,
    list_unfunded_years_tool,
    list_misc_flow_types_tool,
    get_funded_contribution_tool,
    get_unfunded_payment_tool,
    get_misc_cash_flow_tool,
    add_tool,
    percentage_increase_tool,
]
