from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A *thin wrapper* that exposes the helper functions implemented in
``tools_augmented.py`` as callable tools for Hugging-Face’s *smolagents*
framework.

The only purpose of this file is to:
1.  Decorate each helper with ``@_make_tool`` so that *smolagents* can
    perform JSON-schema extraction for function calling.
2.  Publish a list variable ``TOOLS`` containing every wrapped tool – this is
    what ``agent_runner.py`` imports.

Because *smolagents* automatically derives a JSON schema from a tool’s type
hints **and** its docstring, every wrapper below provides a complete Google-
style docstring with explicit ``Args`` / ``Returns`` sections so that schema
extraction succeeds.
"""

from typing import Dict, List, Tuple, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_plan_names as _search_plan_names,
    search_plan_aliases as _search_plan_aliases,
    list_liability_groups as _list_liability_groups,
    get_liability_entries_in_group as _get_liability_entries_in_group,
    get_liability_amount as _get_liability_amount,
    sum_all_liabilities_for_plan as _sum_all_liabilities_for_plan,
)

###############################################################################
# Tool wrappers – each is decorated with @_make_tool so *smolagents* can use it
###############################################################################


@_make_tool
def search_plan_names_tool(keyword: str) -> List[Tuple[int, str]]:
    """Return plans whose *official* name contains ``keyword``.

    Args:
        keyword: Case-insensitive sub-string to look for inside the
            ``plan_name`` column.

    Returns:
        A list of ``(plan_id, plan_name)`` tuples ordered by ``plan_id``.
    """

    return _search_plan_names(keyword)


@_make_tool
def search_plan_aliases_tool(keyword: str) -> List[Tuple[int, str]]:
    """Return plans whose *alias* contains ``keyword``.

    Args:
        keyword: Case-insensitive sub-string to search for within the
            informal aliases stored in the DB.

    Returns:
        A list of ``(plan_id, alias)`` tuples ordered by ``plan_id``.
    """

    return _search_plan_aliases(keyword)


@_make_tool
def list_liability_groups_tool(plan_id: int) -> List[Tuple[int, str]]:
    """List all liability groups that belong to a plan.

    Args:
        plan_id: Unique identifier of the plan whose liability groups should
            be enumerated.

    Returns:
        A list of ``(group_id, group_desc)`` tuples ordered by ``group_id``.
    """

    return _list_liability_groups(plan_id)


@_make_tool
def get_liability_entries_in_group_tool(group_id: int) -> List[Dict[str, Union[str, float]]]:
    """Retrieve every liability entry inside *group_id*.

    Args:
        group_id: Identifier of the liability group obtained via
            :pyfunc:`list_liability_groups_tool`.

    Returns:
        A list where each element is a ``dict`` with keys:
            • ``reference_tag`` (str)
            • ``amount_mil``    (float, millions of USD)
    """

    return _get_liability_entries_in_group(group_id)


@_make_tool
def get_liability_amount_tool(plan_id: int, reference_tag: str) -> float:
    """Return the liability figure for a specific ``reference_tag``.

    Args:
        plan_id:       The plan to look up.
        reference_tag: Textual tag identifying the liability (e.g.
            ``"2008-12-31"`` or ``"acquisition_date"``).

    Returns:
        The liability amount expressed in *millions* of USD.  If more than one
        group stores the same tag, the values are summed before returning.
    """

    return _get_liability_amount(plan_id, reference_tag)


@_make_tool
def sum_all_liabilities_for_plan_tool(plan_id: int) -> float:
    """Return the grand-total across *all* recorded liabilities for a plan.

    WARNING: This helper ignores reference tags and may therefore aggregate
    unrelated figures.  It is exposed intentionally as a potential red herring.

    Args:
        plan_id: Unique identifier of the plan whose liabilities should be
            aggregated.

    Returns:
        Sum of every liability entry belonging to the plan, in millions of USD.
    """

    return _sum_all_liabilities_for_plan(plan_id)

###############################################################################
# Registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    search_plan_names_tool,
    search_plan_aliases_tool,
    list_liability_groups_tool,
    get_liability_entries_in_group_tool,
    get_liability_amount_tool,
    sum_all_liabilities_for_plan_tool,
]
