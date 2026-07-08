from __future__ import annotations

"""Proxy module that exposes the *augmented* finance tools to smolagents.

This file simply wraps the raw helper functions defined in ``tools_augmented.py``
with the ``@smolagents.tools.tool`` decorator so that they can be consumed by
`ToolCallingAgent`.  The public interface expected by ``agent_runner.py`` is a
module-level list named ``TOOLS`` containing **all** available tool objects.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_company_names,
    get_company_id_by_name,
    get_cash_flow_statement_id,
    get_cash_flow_item_amount_millions,
    calculate_percentage_change,
    format_percentage_rounded,
    get_total_net_change_in_cash,
    get_random_company_operating_cash_flow,
)

###############################################################################
# Primary tools required for the Intel cash-flow percentage-increase problem
###############################################################################


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return all company names available in the finance database.

    Returns:
        List[str]: Alphabetically-sorted list of company names.
    """

    return list_company_names()


@_make_tool
def get_company_id_by_name_tool(name: str) -> int:
    """Translate a company *name* to its internal numeric identifier.

    Args:
        name (str): Exact company name, case-sensitive (e.g., "Intel").

    Returns:
        int: Primary-key ``id`` from the ``company`` table.
    """

    return get_company_id_by_name(name)


@_make_tool
def get_cash_flow_statement_id_tool(company_id: int, year: int) -> int:
    """Return the cash-flow *statement* id for a given company and fiscal year.

    Args:
        company_id (int): Internal company id obtained via
            ``get_company_id_by_name_tool``.
        year (int): Fiscal year of interest (e.g., 2013).

    Returns:
        int: Primary-key id of the matching ``cash_flow_statement`` row.
    """

    return get_cash_flow_statement_id(company_id, year)


@_make_tool
def get_cash_flow_item_amount_millions_tool(statement_id: int, category: str) -> int:
    """Return the *amount* (in millions USD) for a specific cash-flow category.

    Args:
        statement_id (int): Id of the cash-flow statement.
        category (str): One of ``operating_activities``, ``investing_activities``,
            ``financing_activities``, ``fx_effect``, or ``net_change_in_cash``.

    Returns:
        int: Amount expressed in millions of USD.
    """

    return get_cash_flow_item_amount_millions(statement_id, category)


@_make_tool
def calculate_percentage_change_tool(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): The more recent number (numerator).
        old_value (float): The comparison baseline (denominator, non-zero).

    Returns:
        float: Percentage change; positive ⇒ increase, negative ⇒ decrease.
    """

    return calculate_percentage_change(new_value, old_value)


@_make_tool
def format_percentage_rounded_tool(value: float) -> str:
    """Round a numeric percentage to the nearest whole number and append "%".

    Args:
        value (float): Raw percentage value (e.g., 9.7).

    Returns:
        str: Rounded string representation (e.g., "10%").
    """

    return format_percentage_rounded(value)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def get_total_net_change_in_cash_tool(company_name: str, year: int) -> int:
    """Return the *net change in cash* figure for a given company/year.

    Mostly a distractor; not necessary for the headline task but exposed for
    completeness.

    Args:
        company_name (str): Human-readable company name.
        year (int): Fiscal year.

    Returns:
        int: Amount (millions USD) recorded under ``net_change_in_cash``.
    """

    return get_total_net_change_in_cash(company_name, year)


@_make_tool
def get_random_company_operating_cash_flow_tool(year: int) -> int:
    """Return the operating cash-flow for a *random* company (distractor).

    Args:
        year (int): Fiscal year of interest.

    Returns:
        int: Operating-activities cash flow in millions USD for a random firm.
    """

    return get_random_company_operating_cash_flow(year)

###############################################################################
# Public inventory expected by agent_runner.py
###############################################################################

TOOLS = [
    list_company_names_tool,
    get_company_id_by_name_tool,
    get_cash_flow_statement_id_tool,
    get_cash_flow_item_amount_millions_tool,
    calculate_percentage_change_tool,
    format_percentage_rounded_tool,
    # Distractors
    get_total_net_change_in_cash_tool,
    get_random_company_operating_cash_flow_tool,
]
