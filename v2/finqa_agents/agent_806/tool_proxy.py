from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper layer that exposes the helper functions contained in
``tools_augmented.py`` as *smolagents* compatible tools.  Each wrapper is
annotated with the ``@_make_tool`` decorator which turns the plain Python
function into a ``smolagents.tools.Tool`` object that an LLM agent can call
via the regular OpenAI / Anthropic function-calling interface.

The set of exported tools mirrors **exactly** the public helpers provided in
``tools_augmented.py`` so that an agent driven by *arbitrary* reasoning logic
has access to the full capability surface (including a few intentionally
irrelevant / distracting ones).
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import *domain* helpers that actually touch the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    get_expense_for_segment,
    get_category_total,
    calculate_percentage_decrease,
    sum_numbers,
    get_marketing_expense,
    get_asset_contract_actions_total,
)

###############################################################################
# Tool wrappers – every argument **must** be documented for smolagents so that
# it can auto-generate the JSON schema required by the OpenAI function-calling
# API.  Use "Args:" style with type hints in the bullet list.
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return the human-readable names of *all* business segments contained 
    in the synthetic database.

    Returns:
        List[str]: A list with the segment names (order is arbitrary).
    """
    return list_all_segments()


@_make_tool
def get_expense_for_segment_tool(year: int, segment_name: str, category: str) -> float:
    """Fetch the booked expense for a specific (year, segment, category) key.

    Args:
        year (int): Fiscal year to query (e.g. ``2015``).
        segment_name (str): Exact segment name as returned by
            ``list_all_segments_tool``.
        category (str): Expense category (case-insensitive match), e.g.
            "Severance and Other Benefits".

    Returns:
        float: Expense amount.  If the combination does not exist the
        underlying helper returns ``0.0``.
    """
    return get_expense_for_segment(year, segment_name, category)


@_make_tool
def get_category_total_tool(year: int, category: str) -> float:
    """Return the company-wide total for ``category`` in the given ``year``.

    Args:
        year (int): Fiscal year (e.g. 2016).
        category (str): Expense category (case-insensitive).

    Returns:
        float: Aggregated amount across all segments.
    """
    return get_category_total(year, category)


@_make_tool
def calculate_percentage_decrease_tool(old_value: float, new_value: float) -> float:
    """Compute percentage *decrease* from ``old_value`` to ``new_value``.

    Args:
        old_value (float): Baseline value (must be non-zero).
        new_value (float): New value to compare against the baseline.

    Returns:
        float: Percentage decrease rounded to two decimals.  Positive output
        indicates a decline.
    """
    return calculate_percentage_decrease(old_value, new_value)


@_make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of all elements in ``numbers``.

    Args:
        numbers (List[float]): A list of numeric values.

    Returns:
        float: Sum of the list elements.
    """
    return sum_numbers(numbers)


# ---------------------------------------------------------------------------
# Distraction / auxiliary tools – not required for the optimal solution but
# exported to faithfully mirror tools_augmented.py
# ---------------------------------------------------------------------------


@_make_tool
def get_marketing_expense_tool(year: int) -> float:
    """Return the company-wide marketing expense for the specified ``year``.

    Args:
        year (int): Fiscal year (e.g. 2016).

    Returns:
        float: Marketing spend in USD.
    """
    return get_marketing_expense(year)


@_make_tool
def get_asset_contract_actions_total_tool(year: int) -> float:
    """Return total amount recorded under "Asset and Contract Actions".

    Args:
        year (int): Fiscal year (e.g. 2015).

    Returns:
        float: Amount booked for asset & contract actions in that year.
    """
    return get_asset_contract_actions_total(year)


# ---------------------------------------------------------------------------
# Public export – the list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_segments_tool,
    get_expense_for_segment_tool,
    get_category_total_tool,
    calculate_percentage_decrease_tool,
    sum_numbers_tool,
    get_marketing_expense_tool,
    get_asset_contract_actions_total_tool,
]
