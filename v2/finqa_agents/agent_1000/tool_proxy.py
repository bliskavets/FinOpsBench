from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions from *tools_augmented.py* as **smolagents** tools.

The ``smolagents.tools.tool`` decorator introspects a function’s signature **and**
its docstring in order to build an OpenAI-style JSON schema.  Therefore every
wrapped function below follows the *Google* doc-string convention, listing each
argument under an ``Args:`` section.  (Failure to do so results in
``DocstringParsingException`` during import – the situation we are fixing.)

The runner script simply imports ``TOOLS`` from this module and feeds it to a
``ToolCallingAgent``.  No business logic lives here – we only forward calls.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw (undecorated) domain functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years as _list_available_fiscal_years,
    get_year_ids_in_range as _get_year_ids_in_range,
    get_category_id_by_name as _get_category_id_by_name,
    get_deduction_amount as _get_deduction_amount,
    get_addition_amount_for_year as _get_addition_amount_for_year,
    get_total_deduction_amount_for_category as _get_total_deduction_amount_for_category,
)

# ---------------------------------------------------------------------------
# Primary tools (needed to solve the task)
# ---------------------------------------------------------------------------

@_make_tool
def list_available_fiscal_years() -> List[int]:
    """Return every fiscal year present in the synthetic database.

    Args:
        None

    Returns:
        List[int]: Sorted list of fiscal years available in ascending order.
    """

    return _list_available_fiscal_years()


@_make_tool
def get_year_ids_in_range(start_year: int, end_year: int) -> List[int]:
    """Translate a span of fiscal years into their internal row-IDs.

    Args:
        start_year: First fiscal year in the desired range (**inclusive**).
        end_year:   Last fiscal year in the desired range (**inclusive**).

    Returns:
        List[int]: Primary-key IDs from the ``fiscal_years`` table that fall
        inside the requested range, ordered chronologically.  Years missing
        from the DB are silently skipped.
    """

    return _get_year_ids_in_range(start_year, end_year)


@_make_tool
def get_category_id_by_name(category_name: str) -> int:
    """Resolve a textual deduction category name to its primary-key ID.

    Args:
        category_name: Exact name stored in the database, e.g.
            "disposition and retirements".

    Returns:
        int: The primary-key ID corresponding to the requested category.
    """

    return _get_category_id_by_name(category_name)


@_make_tool
def get_deduction_amount(year_id: int, category_id: int) -> Optional[float]:
    """Return the deduction amount for a given ``(year_id, category_id)`` pair.

    Args:
        year_id:     Primary-key from the ``fiscal_years`` table.
        category_id: Primary-key from the ``deduction_categories`` table.

    Returns:
        float | None: The deduction amount if one exists, otherwise ``None``.
    """

    return _get_deduction_amount(year_id, category_id)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not required but included for parity with
# the system-prompt description so that no tool-name hallucination occurs).
# ---------------------------------------------------------------------------

@_make_tool
def get_addition_amount_for_year(year: int) -> Optional[float]:
    """Return the recorded *addition* amount (not deduction) for a fiscal year.

    Args:
        year: Fiscal year, e.g. ``2005``.

    Returns:
        float | None: Addition amount for the year, or ``None`` if absent.
    """

    return _get_addition_amount_for_year(year)


@_make_tool
def get_total_deduction_amount_for_category(category_name: str) -> float:
    """Return the total deductions across *all* years for the given category.

    Args:
        category_name: Deduction category name.

    Returns:
        float: Sum of deduction amounts for the category (0.0 if none).
    """

    return _get_total_deduction_amount_for_category(category_name)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_fiscal_years,
    get_year_ids_in_range,
    get_category_id_by_name,
    get_deduction_amount,
    get_addition_amount_for_year,
    get_total_deduction_amount_for_category,
]
