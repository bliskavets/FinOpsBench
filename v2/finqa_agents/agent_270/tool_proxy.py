from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the toolbox (wrapped with `@tool`) that `agent_runner.py` expects.
All computational logic lives in *tools_augmented.py* – here we only wrap
those functions and provide *fully-specified* docstrings so that the
`smolagents` JSON-schema extractor can succeed.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Backend implementations (imported from the augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_award_ids_for_year,
    get_grant_date_fair_values,
    compute_arithmetic_mean,
    calculate_percentage_change,
    get_market_volatility,
    list_employee_purchase_years,
)

# ---------------------------------------------------------------------------
# Public tool wrappers – these are the callables the LLM can invoke
# ---------------------------------------------------------------------------

@_make_tool
def list_award_ids_for_year_tool(year: int) -> List[int]:
    """Return the identifiers of all share-awards granted in *year*.

    Args:
        year: Calendar year for which award IDs should be returned (e.g., ``2006``).

    Returns:
        A list of integer ``award_id`` values corresponding to awards granted in
        the specified year.  The list can be empty if no awards exist for that
        year.
    """
    return list_award_ids_for_year(year)


@_make_tool
def get_grant_date_fair_values_tool(award_id: int) -> List[float]:
    """Retrieve all grant-date *fair-value* figures (USD) for a specific award.

    Args:
        award_id: Unique identifier of the share award whose fair-value entries
            should be fetched.

    Returns:
        A list of floating-point numbers representing the grant-date fair value
        (in USD) of the award.  Currently each award has exactly one entry but
        the interface is future-proofed by returning a list.
    """
    return get_grant_date_fair_values(award_id)


@_make_tool
def compute_arithmetic_mean_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers: A list of numeric values (floats) for which the arithmetic
            mean should be calculated.

    Returns:
        The arithmetic mean of the provided values.  Raises ``ValueError`` if
        the list is empty.
    """
    return compute_arithmetic_mean(numbers)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Calculate the percentage change from *old_value* to *new_value*.

    The formula applied is ``(new_value − old_value) / old_value × 100``.

    Args:
        old_value: Baseline numeric value against which the change is measured.
        new_value: The new numeric value to compare to *old_value*.

    Returns:
        The percentage change expressed as a float.  A positive result denotes
        an increase; a negative result denotes a decrease.
    """
    return calculate_percentage_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal plan
# ---------------------------------------------------------------------------

@_make_tool
def get_market_volatility_tool(year: int) -> float:
    """Return the synthetic market volatility percentage for *year*.

    Args:
        year: Calendar year for which volatility should be retrieved.

    Returns:
        Market volatility expressed as a percentage.  This tool is a decoy and
        is *not* necessary to solve the primary task but is exposed to enlarge
        the action space.
    """
    return get_market_volatility(year)


@_make_tool
def list_employee_purchase_years_tool(employee_id: int) -> List[int]:
    """List calendar years in which an employee made ESPP purchases.

    Args:
        employee_id: Unique identifier of the employee (e.g., ``1053``).

    Returns:
        A list of integer years during which the employee participated in the
        Employee Stock Purchase Plan (ESPP).  Provided mainly as a distraction
        tool.
    """
    return list_employee_purchase_years(employee_id)


# ---------------------------------------------------------------------------
# TOOLS – the list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_award_ids_for_year_tool,
    get_grant_date_fair_values_tool,
    compute_arithmetic_mean_tool,
    calculate_percentage_change_tool,
    get_market_volatility_tool,         # decoy
    list_employee_purchase_years_tool,  # decoy
]
