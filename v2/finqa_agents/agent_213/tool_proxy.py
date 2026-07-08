from __future__ import annotations

"""
tool_proxy.py
-------------
A *smolagents*-compatible façade for the helpers defined in
``tools_augmented.py``.  Every callable is wrapped in the
``@_make_tool`` decorator so that the library can auto-generate a JSON
schema.  **Important:**  the docstring of *each* tool **must** describe
all parameters – otherwise *smolagents* raises an exception.

The public constant ``TOOLS`` is imported by ``agent_runner.py`` and fed
into the ``ToolCallingAgent`` constructor.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Import the underlying helper functions from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_statement_years,
    get_statement_id_by_year,
    list_line_item_names,
    get_line_item_amount,
    compute_percentage_change,
    get_total_operating_expenses,
    list_all_available_metrics,
)

# ---------------------------------------------------------------------------
# Thin wrappers – no extra logic, just the @_make_tool decorator.  The
# docstrings *must* list every argument for the JSON schema generator.
# ---------------------------------------------------------------------------


@_make_tool
def list_statement_years_tool() -> List[int]:
    """Return the fiscal years for which a financial statement exists.

    Args:
        None

    Returns:
        List[int]: Sorted list like ``[2010, 2011, 2012, …]``.
    """

    return list_statement_years()


@_make_tool
def get_statement_id_by_year_tool(year: int) -> int:
    """Return the internal *statement_id* that belongs to ``year``.

    Args:
        year (int): Fiscal year, e.g. ``2017``.

    Returns:
        int: Unique identifier of the statement inside the database.
    """

    return get_statement_id_by_year(year)


@_make_tool
def list_line_item_names_tool(statement_id: int) -> List[str]:
    """List every line-item label that exists under ``statement_id``.

    Args:
        statement_id (int): Identifier previously obtained from
            :pyfunc:`get_statement_id_by_year_tool`.

    Returns:
        List[str]: Alphabetically sorted line-item names.
    """

    return list_line_item_names(statement_id)


@_make_tool
def get_line_item_amount_tool(statement_id: int, line_item_name: str) -> float:
    """Fetch the amount (in millions) for a specific line-item.

    Args:
        statement_id (int): ID as obtained from
            :pyfunc:`get_statement_id_by_year_tool`.
        line_item_name (str): Exact (case-insensitive) label, e.g.
            ``"interest_income"``.

    Returns:
        float: Monetary amount expressed in millions of U.S. dollars.
    """

    return get_line_item_amount(statement_id, line_item_name)


@_make_tool
def compute_percentage_change_tool(
    new_value: float,
    old_value: float,
    digits: int = 1,
) -> float:
    """Compute the percentage change from ``old_value`` to ``new_value``.

    Args:
        new_value (float): Later / more recent figure.
        old_value (float): Earlier / baseline figure.
        digits (int, optional): Decimal places to round to (default ``1``).

    Returns:
        float: Percentage change (positive = growth, negative = decline).
    """

    return compute_percentage_change(new_value, old_value, digits)


###############################################################################
# Supplementary / distraction tools – not required for the canonical answer
###############################################################################


@_make_tool
def get_total_operating_expenses_tool(year: int) -> float:
    """Return *operating_expenses* for the requested fiscal year.

    Args:
        year (int): Fiscal year of interest.

    Returns:
        float: Operating expenses in millions.
    """

    return get_total_operating_expenses(year)


@_make_tool
def list_all_available_metrics_tool() -> List[str]:
    """Return a list of every unique line-item that appears in the database.

    Args:
        None

    Returns:
        List[str]: All distinct line-item names.
    """

    return list_all_available_metrics()


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_statement_years_tool,
    get_statement_id_by_year_tool,
    list_line_item_names_tool,
    get_line_item_amount_tool,
    compute_percentage_change_tool,
    get_total_operating_expenses_tool,
    list_all_available_metrics_tool,
]
