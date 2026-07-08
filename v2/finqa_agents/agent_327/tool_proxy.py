from __future__ import annotations

"""tool_proxy.py
=================
Wrap every PUBLIC function exposed by ``tools_augmented.py`` with
``smolagents.tools.tool`` so that *agent_runner.py* can import the resulting
``TOOLS`` list and pass it into a ``ToolCallingAgent``.

The wrappers do **nothing** except delegate to the real implementation; their
sole purpose is to provide the JSON schema that *smolagents* auto-generates
from the docstrings.
"""

from typing import List, Tuple, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the real domain functions that talk to the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_opening_unrecognized_tax_benefit_balance,
    list_unrecognized_tax_benefit_events,
    get_total_unrecognized_tax_benefit_change,
    compute_ending_unrecognized_tax_benefit_balance,
    sum_numbers,
    calculate_percentage_change,
    get_pension_expense,         # distractor
    get_interest_and_penalties,  # distractor
)

###############################################################################
# Wrapper definitions – keep *one-to-one* correspondence with public tools
###############################################################################

@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the database.

    Returns:
        List[int]: Sorted list like ``[2006, 2007, 2008]``.
    """
    return list_available_fiscal_years()


@_make_tool
def get_opening_unrecognized_tax_benefit_balance_tool(fiscal_year: int) -> int:
    """Opening balance of unrecognized tax benefits.

    Args:
        fiscal_year (int): Year to query, e.g. ``2008``.

    Returns:
        int: Balance in thousands of USD.
    """
    return get_opening_unrecognized_tax_benefit_balance(fiscal_year)


@_make_tool
def list_unrecognized_tax_benefit_events_tool(
    fiscal_year: int,
    include_zero_impact: bool = False,
) -> List[Tuple[str, int]]:
    """List individual change events for a fiscal year.

    Args:
        fiscal_year (int): Year to inspect (e.g. ``2008``).
        include_zero_impact (bool, optional): If ``True`` include zero-impact
            rows. Defaults to ``False``.

    Returns:
        List[Tuple[str, int]]: ``[(event_type, change_k$), ...]``.
    """
    return list_unrecognized_tax_benefit_events(
        fiscal_year, include_zero_impact=include_zero_impact
    )


@_make_tool
def get_total_unrecognized_tax_benefit_change_tool(fiscal_year: int) -> int:
    """Net change (Σ change_k$) for the year.

    Args:
        fiscal_year (int): Year such as ``2008``.

    Returns:
        int: Net change in thousands of USD (may be negative).
    """
    return get_total_unrecognized_tax_benefit_change(fiscal_year)


@_make_tool
def compute_ending_unrecognized_tax_benefit_balance_tool(fiscal_year: int) -> int:
    """Ending balance = opening balance + net change.

    Args:
        fiscal_year (int): Year (e.g. ``2008``).

    Returns:
        int: Ending balance in thousands of USD.
    """
    return compute_ending_unrecognized_tax_benefit_balance(fiscal_year)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Sum a list of integers.

    Args:
        numbers (List[int]): Numbers to add.

    Returns:
        int: Arithmetic sum.
    """
    return sum_numbers(numbers)


@_make_tool
def calculate_percentage_change_tool(
    start_amount: int,
    end_amount: int,
    decimals: int = 1,
) -> float:
    """Calculate percentage change from *start_amount* to *end_amount*.

    Args:
        start_amount (int): Starting value (denominator).
        end_amount (int): Ending value (numerator – start).
        decimals (int, optional): Decimal places to round. Defaults to ``1``.

    Returns:
        float: Percentage change rounded to ``decimals`` places.
    """
    return calculate_percentage_change(start_amount, end_amount, decimals)


# --------------------- Distractor wrappers (noise) -------------------------

@_make_tool
def get_pension_expense_tool(fiscal_year: int) -> int:
    """Return pension expense (irrelevant to main question).

    Args:
        fiscal_year (int): Fiscal year to query.

    Returns:
        int: Expense in thousands of USD.
    """
    return get_pension_expense(fiscal_year)


@_make_tool
def get_interest_and_penalties_tool(fiscal_year: int) -> Tuple[int, int]:
    """Return recognised interest & penalties (also a distraction).

    Args:
        fiscal_year (int): Fiscal year (e.g. ``2008``).

    Returns:
        Tuple[int, int]: ``(interest_k$, penalties_k$)`` both in thousands.
    """
    return get_interest_and_penalties(fiscal_year)


# ---------------------------------------------------------------------------
# Consolidated list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_fiscal_years_tool,
    get_opening_unrecognized_tax_benefit_balance_tool,
    list_unrecognized_tax_benefit_events_tool,
    get_total_unrecognized_tax_benefit_change_tool,
    compute_ending_unrecognized_tax_benefit_balance_tool,
    sum_numbers_tool,
    calculate_percentage_change_tool,
    get_pension_expense_tool,          # distractor
    get_interest_and_penalties_tool,   # distractor
]
