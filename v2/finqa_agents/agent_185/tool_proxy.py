from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrappers around helpers defined in
*tools_augmented.py*.

The HuggingFace *smolagents* library inspects type-hints / docstrings to build
an OpenAI-function-calling JSON schema for every tool.  Certain composite types
(e.g. ``Tuple``) are **not** supported for *input* parameters, therefore we
massage the signatures a bit so that each list parameter has an unambiguous
item-schema.  In particular, `list_cost_records_tool` returns a list whose
items are two-element *arrays* ``[amount_mln, 0.0]`` and `sum_costs_tool`
expects exactly that format.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    fetch_project_id,
    list_cost_records,
    sum_costs,
    compute_percentage_change,
    list_all_projects,
    list_all_departments,
    get_marketing_cost,
)

###############################################################################
# 🔧  Tool wrappers                                                             #
###############################################################################


@_make_tool
def fetch_project_id_tool(project_name: str) -> int:  # noqa: D401
    """Return the internal *project_id* for a human-readable *project_name*.

    Args:
        project_name: Project name (case-insensitive).

    Returns:
        Integer primary-key used inside the synthetic database.
    """

    return fetch_project_id(project_name)


@_make_tool
def list_cost_records_tool(
    project_id: int,
    *,
    year: int,
    cost_type: str = "R&D",
) -> List[List[float]]:  # noqa: D401
    """Retrieve departmental cost rows for *project_id* / *year* / *cost_type*.

    The returned structure is intentionally simplified so that the OpenAI JSON
    schema can describe it without ambiguity – each element is a *two-element*
    array ``[amount_mln, 0.0]`` where the dummy second entry can be ignored.

    Args:
        project_id: Numeric ID from ``fetch_project_id_tool``.
        year: Fiscal year (e.g. ``2009``).
        cost_type: Category of cost – defaults to ``"R&D"``.

    Returns:
        List of arrays where index 0 holds the cost in *millions* of USD.
    """

    raw = list_cost_records(project_id, year=year, cost_type=cost_type)
    # Keep only the numeric amount; pad with a dummy so that every inner list
    # has the same homogeneous numeric schema (required by OpenAI).
    return [[amount, 0.0] for _dept, amount in raw]


@_make_tool
def sum_costs_tool(cost_records: List[List[float]]) -> float:  # noqa: D401
    """Aggregate the numeric amounts contained in *cost_records*.

    Args:
        cost_records: Output from ``list_cost_records_tool`` – each inner list
            **must** have the monetary amount in position 0.

    Returns:
        Total cost expressed in *millions* of USD.
    """

    total = 0.0
    for entry in cost_records:
        if isinstance(entry, (list, tuple)) and entry:
            try:
                total += float(entry[0])
            except (TypeError, ValueError):
                continue
    # Keep identical behaviour to the low-level helper for easier comparisons
    return round(total, 4)


@_make_tool
def compute_percentage_change_tool(previous_value: float, current_value: float) -> str:  # noqa: D401
    """Return the percentage change from *previous_value* to *current_value*.

    Args:
        previous_value: Baseline numeric value.
        current_value: New numeric value.

    Returns:
        Human-readable percentage string, e.g. ``"73%"``.
    """

    return compute_percentage_change(previous_value, current_value)


@_make_tool
def list_all_projects_tool() -> List[str]:  # noqa: D401
    """List every project currently present in the database.

    Returns:
        Alphabetically-sorted list of project names.
    """

    return list_all_projects()


@_make_tool
def list_all_departments_tool() -> List[str]:  # noqa: D401
    """Return the names of all departments stored in the database."""

    return list_all_departments()


@_make_tool
def get_marketing_cost_tool(project_name: str, year: int) -> float:  # noqa: D401
    """Return total *Marketing* spend for *project_name* in *year*.

    Args:
        project_name: Human-readable project name.
        year: Fiscal year (e.g. ``2008``).

    Returns:
        Marketing cost in millions of USD.
    """

    return get_marketing_cost(project_name, year)

###############################################################################
# Public list consumed by *agent_runner.py*                                    #
###############################################################################

TOOLS = [
    fetch_project_id_tool,
    list_cost_records_tool,
    sum_costs_tool,
    compute_percentage_change_tool,
    list_all_projects_tool,
    list_all_departments_tool,
    get_marketing_cost_tool,
]