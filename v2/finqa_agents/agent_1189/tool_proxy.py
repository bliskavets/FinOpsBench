from __future__ import annotations

"""tool_proxy.py

Expose the domain-specific helpers from ``tools_augmented.py`` as
*smolagents* tools so that ``agent_runner.py`` can import the list ``TOOLS``
and register them with the LLM agent.

Docstrings follow the **Google** style that *smolagents* expects when it
auto-generates the JSON schema for each function.  Every argument and return
value therefore has an explicit, one-line description.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_retirement_plans as _list_all_retirement_plans,
    get_plan_id_by_name as _get_plan_id_by_name,
    get_primary_us_pension_plan_name as _get_primary_us_pension_plan_name,
    get_expected_return_on_plan_assets as _get_expected_return_on_plan_assets,
    compute_absolute_difference as _compute_absolute_difference,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################


@_make_tool
def list_all_retirement_plans_tool() -> List[str]:
    """Return the names of *all* retirement plans available.

    Returns:
        List[str]: A list of human-readable plan names ordered by internal id.
    """

    return _list_all_retirement_plans()


@_make_tool
def get_plan_id_by_name_tool(plan_name: str) -> int:
    """Convert a retirement plan name to its numeric ``plan_id``.

    Args:
        plan_name (str): Exact, case-sensitive plan name as returned by
            ``list_all_retirement_plans_tool``.

    Returns:
        int: Internal identifier used by the database for the supplied plan.
    """

    return _get_plan_id_by_name(plan_name)


@_make_tool
def get_primary_us_pension_plan_name_tool() -> str:
    """Return the canonical name of the company’s primary U.S. pension plan.

    Returns:
        str: Canonical name (e.g., "Primary U.S. Pension Plan").
    """

    return _get_primary_us_pension_plan_name()


@_make_tool
def get_expected_return_on_plan_assets_tool(plan_id: int, year: int) -> int:
    """Fetch the expected return on plan assets for a given plan and year.

    Args:
        plan_id (int): Numeric id obtained via ``get_plan_id_by_name_tool``.
        year (int): Four-digit fiscal year (e.g., 2013).

    Returns:
        int: Expected return expressed in *millions* of USD (may be negative).
    """

    return _get_expected_return_on_plan_assets(plan_id, year)


@_make_tool
def compute_absolute_difference_tool(value_a: int, value_b: int) -> int:
    """Compute ``|value_a − value_b|``.

    Args:
        value_a (int): First integer value.
        value_b (int): Second integer value.

    Returns:
        int: Absolute difference between the two values.
    """

    return _compute_absolute_difference(value_a, value_b)


###############################################################################
# Public list consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_all_retirement_plans_tool,
    get_plan_id_by_name_tool,
    get_primary_us_pension_plan_name_tool,
    get_expected_return_on_plan_assets_tool,
    compute_absolute_difference_tool,
]
