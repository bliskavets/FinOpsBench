from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A very thin shim that exposes the *business-logic* helpers defined in
`tools_augmented.py` as *smolagents* tools.  Each wrapper only forwards the
call to the underlying function but provides a **fully-specified docstring**
(in Google style) so that `smolagents` can reliably build a JSON schema for
argument / return-value validation.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the actual implementations that hit the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_fiscal_year_id,
    list_available_statements_for_year,
    list_line_codes_for_year_and_statement,
    get_line_item_amount,
    compute_percentage_increase,
    get_meta_note,
    get_operating_expense,
)

# ---------------------------------------------------------------------------
# Wrapper functions – the only thing the LLM "sees"
# ---------------------------------------------------------------------------


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the synthetic database.

    Args:
        None
    Returns:
        A list of years (e.g., ``[2000, 2001, …]``) sorted in ascending order.
    """

    return list_fiscal_years()


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Translate a calendar year into its internal identifier.

    Args:
        year: Calendar year, such as ``2005``.
    Returns:
        The corresponding ``fiscal_years.id`` integer stored in the DB.

    Raises:
        ValueError: If *year* is not present in the database.
    """

    return get_fiscal_year_id(year)


@_make_tool
def list_available_statements_for_year_tool(year: int) -> List[str]:
    """List financial statement names that have line-items for *year*.

    Args:
        year: Fiscal year of interest (e.g., ``2004``).
    Returns:
        A list of statement identifiers (e.g., ``["income_statement", "schedule_iii"]``).
    """

    return list_available_statements_for_year(year)


@_make_tool
def list_line_codes_for_year_and_statement_tool(year: int, statement: str) -> List[str]:
    """Return every ``line_code`` recorded for the given year & statement.

    Args:
        year: Fiscal year (e.g., ``2005``).
        statement: Exact statement name (e.g., ``"schedule_iii"``).
    Returns:
        A list of machine-friendly line-code strings.
    """

    return list_line_codes_for_year_and_statement(year, statement)


@_make_tool
def get_line_item_amount_tool(year: int, statement: str, line_code: str) -> int:
    """Fetch the numeric amount for one specific line item.

    Args:
        year: Fiscal year (e.g., ``2004``).
        statement: Statement identifier (e.g., ``"schedule_iii"``).
        line_code: Machine-readable code for the line item (e.g., ``"additions_dep_amort_exp"``).
    Returns:
        Integer amount **in thousands of USD**.
    """

    return get_line_item_amount(year, statement, line_code)


@_make_tool
def compute_percentage_increase_tool(base_value: int, new_value: int) -> float:
    """Compute the percentual growth from *base_value* to *new_value*.

    Args:
        base_value: Starting value (denominator of the calculation).
        new_value:  Ending value (numerator of the calculation).
    Returns:
        Percentage change truncated (not rounded) to two decimal places, e.g., ``1.33``.
    """

    return compute_percentage_increase(base_value, new_value)


@_make_tool
def get_meta_note_tool(year: int) -> str:
    """Return the boiler-plate *meta note* associated with a fiscal year.

    Args:
        year: Fiscal year whose note should be retrieved.
    Returns:
        The note text.  (Mostly irrelevant to the main task – included for completeness.)
    """

    return get_meta_note(year)


@_make_tool
def get_operating_expense_tool(year: int) -> int:
    """Return the *operating expense* amount for a given fiscal year.

    Args:
        year: Fiscal year (e.g., ``2006``).
    Returns:
        Operating-expense amount in thousands of USD.
    """

    return get_operating_expense(year)


# ---------------------------------------------------------------------------
# The list that `agent_runner.py` expects to import
# ---------------------------------------------------------------------------

TOOLS = [
    list_fiscal_years_tool,
    get_fiscal_year_id_tool,
    list_available_statements_for_year_tool,
    list_line_codes_for_year_and_statement_tool,
    get_line_item_amount_tool,
    compute_percentage_increase_tool,
    get_meta_note_tool,
    get_operating_expense_tool,
]
