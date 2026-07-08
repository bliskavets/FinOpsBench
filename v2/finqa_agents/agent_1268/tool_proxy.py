from __future__ import annotations

"""tool_proxy.py
=================
Expose the domain-specific helper functions defined in *tools_augmented.py*
as *smolagents* Tools.  Each wrapper simply forwards the call while adding a
complete, well-formed docstring so that *smolagents* can auto-generate a JSON
schema for the tool (this is required at import-time).

The list `TOOLS` at the bottom is what `agent_runner.py` imports and supplies
when constructing the LLM agent.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain functions (business logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_investments,
    filter_investments,
    get_investment_attributes,
    list_fiscal_years_for_investment,
    get_closing_amount,
    sum_amounts,
    compute_difference,
    get_annual_impairment_charge,
)

###############################################################################
# Tool wrappers – each decorated with @_make_tool                           #
###############################################################################

@_make_tool
def list_all_investments_tool() -> List[int]:
    """Return every *investment_id* present in the synthetic finance database.

    Args:
        None
    Returns:
        A list of integer *investment_id* values sorted in ascending order.
    """
    return list_all_investments()


@_make_tool
def filter_investments_tool(
    liquidity: Optional[str] = None,
    accounting_method: Optional[str] = None,
) -> List[int]:
    """Filter investments by their liquidity and/or accounting method.

    Args:
        liquidity: Desired liquidity classification (e.g. ``"non_publicly_traded"``).
            ``None`` acts as a wildcard.
        accounting_method: Desired accounting method (e.g. ``"cost"``).
            ``None`` acts as a wildcard.
    Returns:
        A list of *investment_id* values that satisfy **all** provided criteria.
    """
    return filter_investments(liquidity=liquidity, accounting_method=accounting_method)


@_make_tool
def get_investment_attributes_tool(investment_id: int) -> Tuple[str, str]:
    """Return attributes for a specific investment.

    Args:
        investment_id: Unique identifier of the investment.
    Returns:
        A tuple ``(security_liquidity, accounting_method)`` describing the
        investment.
    """
    return get_investment_attributes(investment_id)


@_make_tool
def list_fiscal_years_for_investment_tool(investment_id: int) -> List[int]:
    """List fiscal years for which a closing amount exists for *investment_id*.

    Args:
        investment_id: The investment whose fiscal years should be listed.
    Returns:
        A sorted list of fiscal year integers.
    """
    return list_fiscal_years_for_investment(investment_id)


@_make_tool
def get_closing_amount_tool(investment_id: int, fiscal_year: int) -> int:
    """Return the closing amount (in thousands USD) for a given investment/year.

    Args:
        investment_id: Unique identifier of the investment.
        fiscal_year:   Fiscal year of interest (e.g., ``2009``).
    Returns:
        The closing amount expressed in *thousands* of USD.
    """
    return get_closing_amount(investment_id, fiscal_year)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Compute the arithmetic sum of the supplied numbers.

    Args:
        amounts: A list of integers.
    Returns:
        The sum of *amounts*.
    """
    return sum_amounts(amounts)


@_make_tool
def compute_difference_tool(newer_amount: int, older_amount: int) -> int:
    """Compute ``newer_amount − older_amount``.

    Args:
        newer_amount: Value for the more recent year.
        older_amount: Value for the earlier year.
    Returns:
        The signed difference (can be negative).
    """
    return compute_difference(newer_amount, older_amount)


@_make_tool
def get_annual_impairment_charge_tool(investment_id: int, fiscal_year: int) -> int:
    """Return the impairment charge (in thousands USD) for an investment/year.

    Args:
        investment_id: Unique identifier of the investment.
        fiscal_year:   Fiscal year of interest.
    Returns:
        The recorded impairment charge or ``0`` if none exists.
    """
    return get_annual_impairment_charge(investment_id, fiscal_year)


# ---------------------------------------------------------------------------
# Public list of tools expected by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_investments_tool,
    filter_investments_tool,
    get_investment_attributes_tool,
    list_fiscal_years_for_investment_tool,
    get_closing_amount_tool,
    sum_amounts_tool,
    compute_difference_tool,
    get_annual_impairment_charge_tool,
]
