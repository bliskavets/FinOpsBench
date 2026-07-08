from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Thin shim that re-exports the helpers from ``tools_augmented.py`` as *smolagents*
compatible tools.  We only wrap each helper with ``@tool`` and make sure the
resulting docstring enumerates **all** parameters so that the JSON schema
extraction performed by *smolagents* succeeds.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_cash_flow_statement_id,
    list_financing_line_items,
    get_financing_line_item_amount,
    calculate_percentage_change,
    list_years_with_statements,
    get_random_financial_ratio,
    calculate_absolute_value,
)

###############################################################################
# Core tools – required to solve the task                                     #
###############################################################################


@_make_tool
def get_cash_flow_statement_id_tool(year: int) -> int:
    """Return the primary-key *id* of the cash-flow statement for ``year``.

    Args:
        year (int): Fiscal year (e.g. ``2007``).

    Returns:
        int: The internal identifier of the corresponding cash-flow statement
        in the ``cash_flow_statements`` table.
    """

    return get_cash_flow_statement_id(year)


@_make_tool
def list_financing_line_items_tool(statement_id: int) -> List[Tuple[str, float]]:
    """List every financing line-item recorded in a cash-flow statement.

    Args:
        statement_id (int): Identifier obtained from
            :func:`get_cash_flow_statement_id_tool`.

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(line_item_name,
        amount_millions_usd)``.
    """

    return list_financing_line_items(statement_id)


@_make_tool
def get_financing_line_item_amount_tool(statement_id: int, line_item_name: str) -> float:
    """Return the numeric amount for a specific financing line-item.

    Args:
        statement_id (int): Cash-flow statement identifier as produced by
            :func:`get_cash_flow_statement_id_tool`.
        line_item_name (str): Exact *snake-case* name of the desired line item
            (e.g. ``"net_cash_used_in_financing_activities"``).

    Returns:
        float: The amount associated with the line item, expressed in millions
        of USD (signed; negative signifies cash outflow).
    """

    return get_financing_line_item_amount(statement_id, line_item_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from ``old_value`` to ``new_value``.

    Formula used: ``(new_value − old_value) / old_value × 100``.

    Args:
        old_value (float): Baseline numeric value.
        new_value (float): New numeric value.

    Returns:
        float: The percentage change.  Sign is preserved (negative means a
        decline).
    """

    return calculate_percentage_change(old_value, new_value)

###############################################################################
# Supplementary / distraction tools – not strictly necessary                  #
###############################################################################


@_make_tool
def list_years_with_statements_tool() -> List[int]:
    """Return every fiscal year for which a cash-flow statement exists.

    Returns:
        List[int]: Sorted list of years available in the synthetic database.
    """

    return list_years_with_statements()


@_make_tool
def get_random_financial_ratio_tool(year: int) -> float:
    """Return a pseudo-random (irrelevant) financial ratio.

    Args:
        year (int): Fiscal year – only used to seed the RNG so the ratio is
            deterministic per year.

    Returns:
        float: A number between ~0.05 and 0.45 that carries **no meaning** for
        the task at hand.  Provided solely as a distractor.
    """

    return get_random_financial_ratio(year)


@_make_tool
def calculate_absolute_value_tool(number: float) -> float:
    """Return the absolute value of ``number``.

    Args:
        number (float): Any real number.

    Returns:
        float: ``abs(number)``.
    """

    return calculate_absolute_value(number)

###############################################################################
# Public registry to be imported by ``agent_runner.py``                       #
###############################################################################

TOOLS = [
    get_cash_flow_statement_id_tool,
    list_financing_line_items_tool,
    get_financing_line_item_amount_tool,
    calculate_percentage_change_tool,
    list_years_with_statements_tool,
    get_random_financial_ratio_tool,
    calculate_absolute_value_tool,
]
