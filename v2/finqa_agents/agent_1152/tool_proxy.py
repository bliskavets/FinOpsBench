from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------------------
This module exposes the **exact same** finance-domain helper functions that
exist in ``tools_augmented.py`` but wraps each of them with smol-agentsʼ
``@tool`` decorator so that the LLM agent can discover / invoke them at
runtime.

The list variable ``TOOLS`` is what ``agent_runner.py`` imports when wiring up
its ``ToolCallingAgent``.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-specific helper functions (UNDECORATED) – imported from toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_prior_year_amount,
    get_category_code_by_keyword,
    get_expense_change_dollar,
    get_expense_change_percent,
    get_yearly_expense_amount,
    list_expense_categories,
)

# ---------------------------------------------------------------------------
#  Public tool wrappers (decorated) – these are what the agent can call
# ---------------------------------------------------------------------------


@_make_tool
def list_expense_categories_tool() -> List[Dict[str, str]]:  # noqa: D401
    """Return every expense category code together with its description.

    Args:
    Returns:
        A list where each element looks like
        ``{"code": "OFD", "description": "Occupancy …"}``.
    """

    return list_expense_categories()


@_make_tool
def get_category_code_by_keyword_tool(keyword: str) -> Optional[str]:  # noqa: D401
    """Find and return the category *code* whose description contains ``keyword``.

    Args:
        keyword: Word or phrase to search for (case-insensitive).
    Returns:
        The matching category code (e.g. ``"OFD"``) or ``None`` if no match is
        found.
    """

    return get_category_code_by_keyword(keyword)


@_make_tool
def get_expense_change_dollar_tool(category_code: str, fiscal_year: int) -> Dict[str, Any]:  # noqa: D401,E501
    """Return the dollar change for a category in a given year.

    Args:
        category_code: Short code identifying the expense category (e.g. "OFD").
        fiscal_year:   The **current** fiscal year whose change *vs. prior year*
                       you want (e.g. ``2008`` to retrieve the 2008-over-2007
                       movement).
    Returns:
        Dict with keys:
            • ``change_id`` – integer identifier that can be supplied to
              :pyfunc:`get_expense_change_percent_tool`.
            • ``change_mn`` – dollar change, in **millions** of USD.
    """

    return get_expense_change_dollar(category_code, fiscal_year)


@_make_tool
def get_expense_change_percent_tool(change_id: int) -> float:  # noqa: D401
    """Given ``change_id`` return the percent change versus the prior year.

    Args:
        change_id: Identifier obtained from
                    :pyfunc:`get_expense_change_dollar_tool`.
    Returns:
        Percent change (float) corresponding to that record.
    """

    return get_expense_change_percent(change_id)


@_make_tool
def calculate_prior_year_amount_tool(change_mn: float, change_pct: float) -> float:  # noqa: D401,E501
    """Compute the *prior-year* amount when dollar & percent movements are known.

    Args:
        change_mn: Dollar change, in millions of USD.
        change_pct: Percent change relative to the prior year (e.g. ``12.0``).
    Returns:
        Prior-year amount, in millions of USD.
    """

    return calculate_prior_year_amount(change_mn, change_pct)


@_make_tool
def get_yearly_expense_amount_tool(category_code: str, fiscal_year: int) -> float:  # noqa: D401,E501
    """Fetch the recorded total amount for a category in a specific year.

    Args:
        category_code: Expense category code (e.g. ``"OFD"``).
        fiscal_year:   Fiscal year of interest (e.g. ``2007``).
    Returns:
        Amount (float) in millions of USD for that category & year.
    """

    return get_yearly_expense_amount(category_code, fiscal_year)


# ---------------------------------------------------------------------------
#  The list expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_expense_categories_tool,
    get_category_code_by_keyword_tool,
    get_expense_change_dollar_tool,
    get_expense_change_percent_tool,
    calculate_prior_year_amount_tool,
    get_yearly_expense_amount_tool,
]
