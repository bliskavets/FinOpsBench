from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in *tools_augmented.py* as
smolagents-compatible tools.  The agent_runner.py script simply imports the
`TOOLS` list defined here and feeds it into a ToolCallingAgent instance.

Each wrapper is decorated with `@_make_tool`, which auto-generates the JSON
schema that smolagents needs for tool invocation.  The wrappers are intentionally
thin – they merely forward arguments to the underlying helper functions.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_statement_types,
    get_statement_id,
    list_item_codes,
    get_item_value,
    compute_net_income,
    get_net_income_direct,
    get_segment_operating_income,
)

###############################################################################
# Core tool wrappers (required for solving the task)                          #
###############################################################################


@_make_tool
def list_statement_types_tool(year: int) -> List[str]:
    """Return all financial-statement types that exist for *year*.

    Args:
        year: Fiscal year (e.g., ``2016``).

    Returns:
        A list of statement-type strings such as ``["GAAP", "NonGAAP"]``.
    """

    return list_statement_types(year)


@_make_tool
def get_statement_id_tool(year: int, statement_type: str) -> int:
    """Fetch the internal ``statement_id`` for a (year, statement_type) pair.

    Args:
        year: Fiscal year of interest.
        statement_type: Statement type (case-insensitive), e.g. ``"GAAP"``.

    Returns:
        The numeric *statement_id* if present; otherwise this function raises
        ``ValueError`` so the agent can react.
    """

    stmt_id: Optional[int] = get_statement_id(year, statement_type)
    if stmt_id is None:
        raise ValueError("Statement not found for the specified year/type.")
    return stmt_id


@_make_tool
def list_item_codes_tool(statement_id: int) -> List[str]:
    """List all line-item codes contained in a financial statement.

    Args:
        statement_id: Identifier of the statement whose items should be listed.

    Returns:
        A list of strings like ``["OPER_INC", "TAX_EXP", "NET_INC"]``.
    """

    return list_item_codes(statement_id)


@_make_tool
def get_item_value_tool(statement_id: int, item_code: str) -> float:
    """Retrieve the numeric value (in millions) of a specific line-item.

    Args:
        statement_id: Statement identifier.
        item_code: Line-item code (e.g., ``"OPER_INC"``).

    Returns:
        The monetary amount in *millions* of USD.
    """

    return get_item_value(statement_id, item_code)


@_make_tool
def compute_net_income_tool(operating_income: float, income_tax_expense: float) -> int:
    """Compute Net Income = Operating Income − Income Tax Expense.

    Args:
        operating_income: Operating Income (in millions).
        income_tax_expense: Income Tax Expense (in millions).

    Returns:
        Net Income rounded to the nearest million (integer).
    """

    return compute_net_income(operating_income, income_tax_expense)

###############################################################################
# Supplementary / distraction wrappers                                        #
###############################################################################


@_make_tool
def get_net_income_direct_tool(statement_id: int) -> float:
    """Return Net Income directly if the statement already reports it.

    Args:
        statement_id: Identifier of the financial statement.

    Returns:
        Net Income (in millions).  If the figure is absent, ``ValueError`` is
        raised so the agent can decide on an alternate path.
    """

    value = get_net_income_direct(statement_id)
    if value is None:
        raise ValueError("Net Income not present for this statement.")
    return value


@_make_tool
def get_segment_operating_income_tool(year: int, segment_name: str) -> float:
    """Return operating income for a specific business segment (decoy helper).

    Args:
        year: Fiscal year.
        segment_name: Name of the segment (case-insensitive).

    Returns:
        Operating income for the requested segment.  Raises ``ValueError`` if
        the (year, segment) pair does not exist.
    """

    value = get_segment_operating_income(year, segment_name)
    if value is None:
        raise ValueError("Segment/year combination not found.")
    return value


###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_statement_types_tool,
    get_statement_id_tool,
    list_item_codes_tool,
    get_item_value_tool,
    compute_net_income_tool,
    get_net_income_direct_tool,
    get_segment_operating_income_tool,
]
