from __future__ import annotations

"""tool_proxy.py

Expose the helpers from ``tools_augmented.py`` as *smolagents* tools that can
be consumed by ``agent_runner.py``.  The only responsibility of this file is
wrapping the raw Python callables with the ``@_make_tool`` decorator **and**
providing doc-strings that satisfy *smolagents*' JSON-schema generator (i.e.
all arguments must be documented under an ``Args:`` section).
"""

from typing import List

# ---------------------------------------------------------------------------
# Business-logic layer (already implemented & unit-tested elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_plan_type_id as _find_plan_type_id,
    find_category_id as _find_category_id,
    get_amount_by_ids as _get_amount_by_ids,
    list_all_countries as _list_all_countries,
    list_years_for_plan as _list_years_for_plan,
)

# ``smolagents`` decorator that converts a normal function into a Tool object
from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – required for the benchmark task                               #
###############################################################################


@_make_tool
def find_plan_type_id_tool(plan_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a savings / pension plan.

    Args:
        plan_name: The exact textual name of the plan as stored in the DB
            (e.g., "Savings Plan").

    Returns:
        The integer ``id`` that uniquely represents the plan in the
        ``plan_types`` table.
    """
    return _find_plan_type_id(plan_name)


@_make_tool
def find_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a contribution / expense category.

    Args:
        category_name: The full textual label of the category (for instance
            "Discretionary Company Contribution" or "Participant Forfeitures").

    Returns:
        The integer ``id`` corresponding to the supplied category name in the
        ``contribution_categories`` table.
    """
    return _find_category_id(category_name)


@_make_tool
def get_amount_by_ids_tool(
    year: int,
    plan_type_id: int,
    category_id: int,
    country: str = "domestic",
) -> float:  # noqa: D401
    """Return a monetary amount (in millions of USD) for the given key.

    Args:
        year: Fiscal year, e.g., ``2018``.
        plan_type_id: Numeric identifier obtained from
            ``find_plan_type_id_tool``.
        category_id: Numeric identifier obtained from
            ``find_category_id_tool``.
        country: Country label as recorded in the database (defaults to
            ``"domestic"``).

    Returns:
        The *amount* (float, millions) that matches the composite key
        ``(year, plan_type_id, category_id, country)``.
    """
    return _get_amount_by_ids(year, plan_type_id, category_id, country)

###############################################################################
# Supplementary / exploratory tools – not essential for correct answer       #
###############################################################################


@_make_tool
def list_all_countries_tool() -> List[str]:  # noqa: D401
    """Return every distinct country label present in the database.

    Args:
        None

    Returns:
        A list of country strings sorted alphabetically (e.g., ``["domestic", "foreign"]``).
    """
    return _list_all_countries()


@_make_tool
def list_years_for_plan_tool(plan_name: str) -> List[int]:  # noqa: D401
    """List all fiscal years for which data exists for the specified plan.

    Args:
        plan_name: The textual name of the plan whose year coverage you want
            to inspect (e.g., "Savings Plan").

    Returns:
        A sorted list of integer years that contain any records for the plan.
    """
    return _list_years_for_plan(plan_name)

###############################################################################
# Public export consumed by ``agent_runner.py``                              #
###############################################################################

TOOLS = [
    find_plan_type_id_tool,
    find_category_id_tool,
    get_amount_by_ids_tool,
    list_all_countries_tool,   # distraction
    list_years_for_plan_tool,  # distraction
]
