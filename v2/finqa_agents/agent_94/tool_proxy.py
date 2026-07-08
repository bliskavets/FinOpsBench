from __future__ import annotations

"""
tool_proxy.py
-------------
This file exposes the exact same high-level callable tools that exist in
`tools_augmented.py`, but wrapped with Hugging-Face *smolagents*' `@tool`
decorator so that they can be consumed by a `ToolCallingAgent`.
The module is imported by `agent_runner.py`, which expects a **TOOLS** list
containing these wrapped callables.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    locate_loan_code_by_keywords,
    fetch_principal_value_and_unit,
    convert_amount_to_billions,
    fetch_installment_percentage,
    compute_installment_cash_amount,
    # Distractors
    list_all_interest_margins,
    get_installment_due_date,
)

################################################################################
#                            Core tool wrappers                                #
################################################################################


@_make_tool
def locate_loan_code_by_keywords_tool(keyword: str, start_year: Optional[int] = None) -> List[str]:
    """Return loan codes whose *name* contains ``keyword`` (case-insensitive).

    Args:
        keyword: Sub-string to search for in loan *name*.
        start_year: Optional exact start-year to filter on.
    Returns:
        A list of matching loan-code strings (may be empty).
    """

    return locate_loan_code_by_keywords(keyword, start_year=start_year)


@_make_tool
def fetch_principal_value_and_unit_tool(loan_code: str) -> Optional[Tuple[float, str]]:
    """Return the principal amount and its unit for ``loan_code``.

    Args:
        loan_code: Identifier of the loan (e.g. "TL2015").
    Returns:
        Tuple ``(amount, unit)`` with *unit* one of "thousand", "million",
        or "billion".  Returns *None* if the loan has no principal row.
    """

    return fetch_principal_value_and_unit(loan_code)


@_make_tool
def convert_amount_to_billions_tool(amount: float, unit: str) -> float:
    """Convert ``amount`` expressed in ``unit`` to *billions* of USD.

    Args:
        amount: Numeric amount.
        unit: Unit string – "thousand", "million" or "billion".
    Returns:
        Amount in billions of USD.
    """

    return convert_amount_to_billions(amount, unit)


@_make_tool
def fetch_installment_percentage_tool(loan_code: str, installment_no: int = 1) -> Optional[float]:
    """Fetch the percentage value for a given installment of ``loan_code``.

    Args:
        loan_code: Loan identifier.
        installment_no: Sequence number of the installment (default 1).
    Returns:
        Percentage (float) or *None* if not recorded.
    """

    return fetch_installment_percentage(loan_code, installment_no=installment_no)


@_make_tool
def compute_installment_cash_amount_tool(principal_billion: float, percentage: float) -> float:
    """Compute the cash amount represented by ``percentage`` of ``principal_billion``.

    Args:
        principal_billion: Principal expressed in billions of USD.
        percentage: Percentage of principal.
    Returns:
        Cash amount in billions.
    """

    return compute_installment_cash_amount(principal_billion, percentage)

################################################################################
#                       Supplementary / distraction tools                      #
################################################################################


@_make_tool
def list_all_interest_margins_tool(loan_code: str) -> List[Tuple[str, float]]:
    """Return the *(rate_type, margin)* rows for ``loan_code`` from *interest_rates*.

    Args:
        loan_code: Identifier of the loan.
    Returns:
        List of tuples containing rate type and margin.
    """

    return list_all_interest_margins(loan_code)


@_make_tool
def get_installment_due_date_tool(loan_code: str, installment_no: int = 1) -> Optional[str]:
    """Return the ISO-8601 due-date for the specified installment.

    Args:
        loan_code: Loan identifier.
        installment_no: Installment number (default 1).
    Returns:
        Due-date string or *None* if not found.
    """

    return get_installment_due_date(loan_code, installment_no)

################################################################################
#                             Public TOOLS list                                #
################################################################################

TOOLS = [
    locate_loan_code_by_keywords_tool,
    fetch_principal_value_and_unit_tool,
    convert_amount_to_billions_tool,
    fetch_installment_percentage_tool,
    compute_installment_cash_amount_tool,
    # Distractors – still exposed to match original environment.
    list_all_interest_margins_tool,
    get_installment_due_date_tool,
]