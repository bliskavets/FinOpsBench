from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the toolkit that *agent_runner.py* expects.
Every helper from `tools_augmented.py` is wrapped with the
`@smolagents.tools.tool` decorator so that the HuggingFace *smolagents*
framework can discover and invoke it at runtime.  The decorated callables are
collected into the `TOOLS` list which `agent_runner.py` imports.

IMPORTANT:  *smolagents* validates the docstring of each tool and will raise an
exception if any argument or the return value is undocumented.  Therefore each
wrapper below contains **fully-specified** docstrings for all parameters and
return types.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level business logic lives in tools_augmented.py – import it first
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_loans,
    get_loan_id,
    sum_transactions_by_type,
    list_transactions,
    get_ending_balance_billion,
    convert_million_to_dollars,
    convert_billion_to_dollars,
    calculate_percentage,
    total_interest_paid,
    total_fees_paid,
)

# ---------------------------------------------------------------------------
# Decorated wrappers – these are the actual *tools* exposed to the agent
# ---------------------------------------------------------------------------


@_make_tool
def list_available_loans_tool() -> List[str]:
    """Return an alphabetically-sorted list with the names of all loans.

    Args:
    Returns:
        list[str]: Names of every loan present in the synthetic finance
        database, sorted A→Z.
    """
    return list_available_loans()


@_make_tool
def get_loan_id_tool(loan_name: str) -> int:
    """Retrieve the internal numeric identifier for a given loan.

    Args:
        loan_name (str): The *exact* loan name as stored in the database
            (e.g. "U.S. Term Loan Facility").
    Returns:
        int: Primary-key value that uniquely identifies the requested loan.
    """
    return get_loan_id(loan_name)


@_make_tool
def sum_transactions_by_type_tool(loan_name: str, year: int, tx_type: str) -> float:
    """Aggregate the total amount of a specific transaction type.

    Args:
        loan_name (str): Name of the loan whose transactions are examined.
        year (int): Fiscal year to include in the aggregation (e.g. 2015).
        tx_type (str): Transaction category to sum – common values are
            "principal_payment", "interest_payment" or "fee".
    Returns:
        float: The aggregated amount *in millions of USD* for the requested
        filters.
    """
    return sum_transactions_by_type(loan_name, year, tx_type)


@_make_tool
def list_transactions_tool(loan_name: str, year: int) -> List[Dict[str, Any]]:
    """Return the full list of transactions for a loan in a given year.

    Args:
        loan_name (str): Name of the loan.
        year (int): Fiscal year of interest.
    Returns:
        list[dict]: Each dictionary contains ``tx_date`` (ISO str), ``tx_type``
        (str) and ``amount_million`` (float).
    """
    return list_transactions(loan_name, year)


@_make_tool
def get_ending_balance_billion_tool(loan_name: str, year: int) -> float:
    """Fetch the year-end outstanding balance for the specified loan.

    Args:
        loan_name (str): Name of the loan.
        year (int): Fiscal year whose ending balance is requested.
    Returns:
        float: Ending balance expressed **in billions of USD**.
    """
    return get_ending_balance_billion(loan_name, year)


@_make_tool
def convert_million_to_dollars_tool(millions: float) -> float:
    """Convert a value from millions of USD to plain dollars.

    Args:
        millions (float): Monetary figure expressed in millions (e.g. 2.5 means
            USD 2 500 000).
    Returns:
        float: The equivalent amount in plain dollars.
    """
    return convert_million_to_dollars(millions)


@_make_tool
def convert_billion_to_dollars_tool(billions: float) -> float:
    """Convert a value from billions of USD to plain dollars.

    Args:
        billions (float): Monetary figure expressed in billions (e.g. 1.2 means
            USD 1 200 000 000).
    Returns:
        float: The equivalent amount in plain dollars.
    """
    return convert_billion_to_dollars(billions)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> str:
    """Compute *numerator* as a percentage of *denominator* and format nicely.

    Args:
        numerator (float): Part value (must be in the same units as
            ``denominator``).
        denominator (float): Whole value.
    Returns:
        str: Percentage formatted as a string (e.g. "20%" or "33.33%").
    """
    return calculate_percentage(numerator, denominator)


# --------------------------- Distraction helpers ---------------------------


@_make_tool
def total_interest_paid_tool(loan_name: str, year: int) -> float:
    """Sum of interest payments (decoy helper).

    Args:
        loan_name (str): Name of the loan.
        year (int): Fiscal year.
    Returns:
        float: Total interest paid (in millions of USD).
    """
    return total_interest_paid(loan_name, year)


@_make_tool
def total_fees_paid_tool(loan_name: str, year: int) -> float:
    """Sum of miscellaneous fees (another decoy helper).

    Args:
        loan_name (str): Name of the loan.
        year (int): Fiscal year.
    Returns:
        float: Total fees paid (in millions of USD).
    """
    return total_fees_paid(loan_name, year)


# ---------------------------------------------------------------------------
# The list that agent_runner.py imports
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_loans_tool,
    get_loan_id_tool,
    sum_transactions_by_type_tool,
    list_transactions_tool,
    get_ending_balance_billion_tool,
    convert_million_to_dollars_tool,
    convert_billion_to_dollars_tool,
    calculate_percentage_tool,
    total_interest_paid_tool,
    total_fees_paid_tool,
]
