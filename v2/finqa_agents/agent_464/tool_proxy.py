from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions from *tools_augmented.py* as
HuggingFace **smolagents** tools so that `agent_runner.py` can simply import
`TOOLS` and pass them to a `ToolCallingAgent`.

IMPORTANT:  The *smolagents* toolkit auto-generates a JSON schema for every
wrapped function by inspecting its **type hints** *and* its **docstring**.
Therefore every argument appearing in the function signature MUST be
accompanied by a corresponding description inside an ``Args:`` section of the
 docstring.  Failing to do so will raise a ``DocstringParsingException``.
"""

from typing import List, Tuple, Optional, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (no LLM specific code)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_loans,
    list_payment_level_years,
    get_quarterly_principal_amount,
    list_quarterly_payments,
    describe_payment_schedule,
)

###############################################################################
# 1.  Wrap each helper with @_make_tool so that the agent can invoke it.
###############################################################################


@_make_tool
def list_all_loans_tool() -> List[str]:
    """Return the names of **all** loans stored in the synthetic database.

    Args:
        None
    Returns:
        A list of loan names sorted alphabetically.
    """

    return list_all_loans()


@_make_tool
def list_payment_level_years_tool(loan_name: str, start_year: int, end_year: int) -> List[int]:
    """Identify every calendar year in which a *new* quarterly principal-payment
    level begins for the specified loan within the inclusive range
    ``[start_year, end_year]``.

    Args:
        loan_name: Full descriptive loan name (e.g., "UK Acquisition Term Loan").
        start_year: First calendar year of the interval (inclusive).
        end_year: Last calendar year of the interval (inclusive).
    Returns:
        A sorted list of milestone years; the list may be empty when no change
        occurs in the specified window.
    """

    return list_payment_level_years(loan_name, start_year, end_year)


@_make_tool
def get_quarterly_principal_amount_tool(loan_name: str, effective_year: int) -> Optional[int]:
    """Fetch the **quarterly** principal amount that *starts* in ``effective_year``
    for the provided ``loan_name``.

    Args:
        loan_name: Full descriptive name of the loan (e.g., "UK Acquisition Term Loan").
        effective_year: Calendar year when the payment level first becomes effective.
    Returns:
        The amount (USD-millions) due each quarter starting that year, or
        ``None`` if the year is not a milestone for the loan.
    """

    return get_quarterly_principal_amount(loan_name, effective_year)


# ------------------------  Optional / distraction helpers --------------------


@_make_tool
def list_quarterly_payments_tool(loan_name: str, start_year: int, end_year: int) -> List[Tuple[str, int]]:
    """Return **every** individual quarterly principal cash outflow for the loan
    between ``start_year`` and ``end_year`` (inclusive).

    Args:
        loan_name: Exact loan name to query.
        start_year: Beginning of the date window (inclusive).
        end_year: End of the date window (inclusive).
    Returns:
        A list of tuples of the form ``(payment_date_iso, amount_million)``
        ordered by date.
    """

    return list_quarterly_payments(loan_name, start_year, end_year)


@_make_tool
def describe_payment_schedule_tool(loan_name: str) -> List[Dict[str, int]]:
    """Return the full set of payment-level milestones for ``loan_name``.

    Args:
        loan_name: Full descriptive name of the loan whose schedule is
            requested.
    Returns:
        A list of dictionaries, each with keys ``effective_year`` and
        ``quarterly_amount_million``.
    """

    return describe_payment_schedule(loan_name)


###############################################################################
# 2.  Aggregate every tool into the list expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_all_loans_tool,
    list_payment_level_years_tool,
    get_quarterly_principal_amount_tool,
    # Optional / distraction tools
    list_quarterly_payments_tool,
    describe_payment_schedule_tool,
]
