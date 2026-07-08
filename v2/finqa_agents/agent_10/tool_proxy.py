from __future__ import annotations

"""tool_proxy.py

Expose the domain-specific helper functions found in ``tools_augmented.py`` as
*smolagents* tools so that ``agent_runner.py`` can build an agent that calls
them.  The wrappers add **no business logic** – they merely delegate to the
underlying helpers while providing well-formed, fully-documented docstrings so
that *smolagents* can derive a JSON schema for each tool.
"""

from typing import List
import os

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers – the real work happens here
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_plan_identifier,
    fetch_plan_assets,
    calculate_difference,
    list_plans_by_category,
    fetch_annual_contribution,
    DB_PATH,
)
from synthetic_db_generator_augmented import create_augmented_db

# ---------------------------------------------------------------------------
# Ensure the SQLite database exists before any tool is invoked.  Importing this
# module should therefore be safe even if the DB has not been generated yet.
# ---------------------------------------------------------------------------
if not os.path.exists(DB_PATH):
    create_augmented_db(DB_PATH)

# ---------------------------------------------------------------------------
# Tool wrappers – these are what the LLM agent can call.
# ---------------------------------------------------------------------------

@_make_tool
def resolve_plan_identifier_tool(identifier: str) -> int:  # noqa: D401,E501
    """Return the *internal* numerical plan-ID for the supplied identifier.

    Args:
        identifier: Human-readable plan name **or** any recognised alias
            (case-insensitive).  Examples include ``"General Mills Savings
            Plan"`` or the alias ``"GMSP"``.

    Returns:
        Integer primary-key ID used internally by the SQLite database.
    """
    return resolve_plan_identifier(identifier)


@_make_tool
def fetch_plan_assets_tool(plan_id: int, fiscal_year: int) -> float:  # noqa: D401,E501
    """Fetch *net assets* (in USD **millions**) for ``plan_id`` in ``fiscal_year``.

    Args:
        plan_id: Internal identifier obtained from
            :pyfunc:`resolve_plan_identifier_tool`.
        fiscal_year: Four-digit fiscal year, e.g. ``2008``.

    Returns:
        Net-asset value expressed in millions of U.S. dollars.
    """
    return fetch_plan_assets(plan_id, fiscal_year)


@_make_tool
def calculate_difference_tool(later_value: float, earlier_value: float) -> float:  # noqa: D401,E501
    """Compute ``later_value − earlier_value`` rounded to one decimal place.

    Args:
        later_value: The figure from the *later* period (e.g. assets in 2008).
        earlier_value: The figure from the *earlier* period (e.g. assets in
            2007).

    Returns:
        Arithmetic difference rounded to one decimal place.
    """
    return calculate_difference(later_value, earlier_value)


# ––– Optional / distractor tools (not required for the optimal solve path) –––

@_make_tool
def list_plans_by_category_tool(category: str) -> List[str]:  # noqa: D401,E501
    """List names of all plans that belong to ``category``.

    Args:
        category: Plan category such as ``"Defined Contribution"`` or
            ``"Defined Benefit"`` (case-insensitive).

    Returns:
        A list of plan names within the specified category.
    """
    return list_plans_by_category(category)


@_make_tool
def fetch_annual_contribution_tool(plan_id: int, fiscal_year: int) -> float:  # noqa: D401,E501
    """Return total *contributions* (USD millions) made to a plan in a year.

    Args:
        plan_id: Internal plan identifier.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Total contributions expressed in millions of U.S. dollars.
    """
    return fetch_annual_contribution(plan_id, fiscal_year)


# ---------------------------------------------------------------------------
# Aggregated list imported by ``agent_runner.py``
# ---------------------------------------------------------------------------
TOOLS = [
    resolve_plan_identifier_tool,
    fetch_plan_assets_tool,
    calculate_difference_tool,
    list_plans_by_category_tool,
    fetch_annual_contribution_tool,
]
