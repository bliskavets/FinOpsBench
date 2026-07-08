from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-database helper functions as *smolagents* tools so that
`agent_runner.py` can build a `ToolCallingAgent` with them.

We simply wrap the core helpers defined in `tools_augmented.py` with the
`@_make_tool` decorator and then collect them into the public ``TOOLS`` list
that `agent_runner.py` expects.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_categories,
    get_category_id,
    get_expense_amount,
    calculate_percentage_change,
    # Extra / distraction helpers – not required to solve the task but useful
    # to demonstrate that additional tools can be surfaced just as easily.
    get_marketing_expense,
    get_adjusted_expense,
)

# ---------------------------------------------------------------------------
# Core tools that are actually needed for the task
# ---------------------------------------------------------------------------


@_make_tool
def list_all_categories_tool() -> List[str]:  # type: ignore[valid-type]
    """Return the names of every expense category stored in the database.

    Args:
        None

    Returns:
        List[str]: A list such as ``["General and Administrative", "Marketing", ...]``.
    """

    return list_all_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # type: ignore[valid-type]
    """Translate ``category_name`` into its internal numeric ``category_id``.

    Args:
        category_name (str): Exact name of the expense category.

    Returns:
        int: Internal identifier for the given category.
    """

    return get_category_id(category_name)


@_make_tool
def get_expense_amount_tool(category_id: int, year: int) -> float:  # type: ignore[valid-type]
    """Return the expense amount (in millions USD) for ``category_id`` and ``year``.

    Args:
        category_id (int): Numeric ID of the expense category.
        year (int): Fiscal year, e.g. 2012.

    Returns:
        float: Expense expressed in millions of U.S. dollars.
    """

    return get_expense_amount(category_id, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:  # type: ignore[valid-type]
    """Compute the % change from ``old_value`` to ``new_value`` (1-dp rounding).

    Args:
        old_value (float): Baseline amount.
        new_value (float): New amount.

    Returns:
        float: Percentage change rounded to one decimal place.
    """

    return calculate_percentage_change(old_value, new_value)

# ---------------------------------------------------------------------------
# Optional / distraction tools (not needed for correct answer but available)
# ---------------------------------------------------------------------------


@_make_tool
def get_marketing_expense_tool(year: int) -> float:  # type: ignore[valid-type]
    """Return Marketing expense (millions USD) for ``year``.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Marketing expense in millions.
    """

    return get_marketing_expense(year)


@_make_tool
def get_adjusted_expense_tool(category_id: int, year: int) -> float:  # type: ignore[valid-type]
    """Return *adjusted* expense for ``category_id`` and ``year``.

    Combines the base expense with any adjustments recorded in
    ``expense_adjustments``.

    Args:
        category_id (int): Category identifier.
        year (int): Fiscal year.

    Returns:
        float: Adjusted expense amount (millions USD).
    """

    return get_adjusted_expense(category_id, year)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_categories_tool,
    get_category_id_tool,
    get_expense_amount_tool,
    calculate_percentage_change_tool,
    # The following are incidental; they do not harm and may be useful for
    # other exploratory queries.
    get_marketing_expense_tool,
    get_adjusted_expense_tool,
]
