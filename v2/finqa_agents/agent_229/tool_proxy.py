from __future__ import annotations

"""tool_proxy.py

Expose the augmented-finance helper functions as *smolagents* compatible
"tools" so that they can be consumed by `agent_runner.py` (or any other
smolagents-based agent).

Each public function in ``tools_augmented.py`` that might be useful to an
agent is wrapped with the ``@tool`` decorator provided by *smolagents*.
The wrappers do **no** extra work – they simply forward the call – but their
well-structured docstrings let *smolagents* automatically derive a JSON
schema for tool usage.
"""

from typing import List

from smolagents.tools import tool as _make_tool

import tools_augmented as _t

###############################################################################
# Core task-relevant tools                                                    #
###############################################################################


@_make_tool
def list_financial_statement_types_tool(year: int) -> List[str]:
    """List all statement types available for *year*.

    Args:
        year (int): Fiscal year, e.g. ``2004``.

    Returns:
        List[str]: Distinct statement types such as "Balance Sheet" or
            "Income Statement".
    """
    return _t.list_financial_statement_types(year)


@_make_tool
def get_statement_id_tool(year: int, statement_type: str) -> int:
    """Fetch the primary-key id of a financial statement.

    Args:
        year (int): Fiscal year, e.g. ``2004``.
        statement_type (str): Category of statement, e.g. ``"Balance Sheet"``.

    Returns:
        int: Internal identifier for the requested statement.
    """
    return _t.get_statement_id(year, statement_type)


@_make_tool
def list_line_items_tool(fs_id: int) -> List[str]:
    """Return every line-item name contained in a statement.

    Args:
        fs_id (int): Identifier returned by ``get_statement_id_tool``.

    Returns:
        List[str]: Names of the line items present in the statement.
    """
    return _t.list_line_items(fs_id)


@_make_tool
def fetch_line_item_amount_tool(fs_id: int, line_item: str) -> float:
    """Retrieve the USD amount for a given *line_item* in a statement.

    Args:
        fs_id (int): Statement identifier.
        line_item (str): Exact line-item label to query.

    Returns:
        float: Numeric value in USD (millions).
    """
    return _t.fetch_line_item_amount(fs_id, line_item)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline figure (denominator).
        new_value (float): Comparative figure (numerator).

    Returns:
        str: Signed, whole-percent string such as "-24%" or "+7%".
    """
    return _t.calculate_percentage_change(old_value, new_value)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution  #
###############################################################################


@_make_tool
def get_total_assets_tool(year: int) -> float:
    """Return *Total Assets* for the specified year (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Total assets in USD (millions).
    """
    return _t.get_total_assets(year)


@_make_tool
def get_revenue_tool(year: int) -> float:
    """Return *Revenue* for the specified year (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Revenue amount in USD (millions).
    """
    return _t.get_revenue(year)

###############################################################################
# Public list of tools expected by agent_runner.py                            #
###############################################################################

TOOLS = [
    list_financial_statement_types_tool,
    get_statement_id_tool,
    list_line_items_tool,
    fetch_line_item_amount_tool,
    calculate_percentage_change_tool,
    get_total_assets_tool,   # distractor
    get_revenue_tool,        # distractor
]
