from __future__ import annotations

"""Proxy module that exposes the *public* helpers from `tools_augmented.py`
wrapped with the `@_make_tool` decorator expected by HuggingFace *smolagents*.

The list `TOOLS` is imported by `agent_runner.py` and therefore **must**
contain every callable that the LLM agent can invoke.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# Low-level business logic implemented elsewhere
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    list_entities_by_category,
    resolve_entity_id,
    get_fiscal_year_end,
    get_cumulative_value_by_id,
    calculate_return_percentage,
    calculate_outperformance,
    compute_average_cumulative,  # ← deliberate distractor
)

# The decorator that converts a plain python function into a smolagents Tool
from smolagents.tools import tool as _make_tool

###############################################################################
# Wrapper layer: every tool gets a thin, well-documented facade so that        #
# *smolagents* can auto-generate the JSON schema to pass to the LLM.           #
###############################################################################


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return every entity name stored in the synthetic finance database.

    Args:
        None
    Returns:
        A list of entity names (companies, indices, etc.) sorted alphabetically.
    """

    return list_all_entities()


@_make_tool
def list_entities_by_category_tool(category: str) -> List[str]:
    """Return the names of all entities that belong to *category*.

    Args:
        category: A category such as "company" or "index".
    Returns:
        List of entity names within the requested category.
    """

    return list_entities_by_category(category)


@_make_tool
def resolve_entity_id_tool(entity_name: str) -> Optional[int]:
    """Translate a human-readable *entity_name* into its numeric identifier.

    Args:
        entity_name: Name of the entity (case-insensitive).
    Returns:
        The numeric entity_id if found, otherwise ``None``.
    """

    return resolve_entity_id(entity_name)


@_make_tool
def get_fiscal_year_end_tool(year: int) -> str:
    """Return the fiscal year-end date (always YYYY-09-30) for *year*.

    Args:
        year: Four-digit year (e.g., 2011).
    Returns:
        ISO-formatted date string representing September-30 of *year*.
    """

    return get_fiscal_year_end(year)


@_make_tool
def get_cumulative_value_by_id_tool(entity_id: int, cal_date: str) -> Optional[float]:
    """Retrieve the cumulative total-return value for *entity_id* on *cal_date*.

    Args:
        entity_id: Numeric identifier of the entity.
        cal_date:  Date string in ISO format (YYYY-MM-DD).
    Returns:
        Float cumulative value if present, else ``None``.
    """

    return get_cumulative_value_by_id(entity_id, cal_date)


@_make_tool
def calculate_return_percentage_tool(initial_value: float, final_value: float) -> float:
    """Calculate the total return percentage between two cumulative values.

    Args:
        initial_value: Starting cumulative value.
        final_value:   Ending cumulative value.
    Returns:
        The percentage return (final minus initial).
    """

    return calculate_return_percentage(initial_value, final_value)


@_make_tool
def calculate_outperformance_tool(return_a: float, return_b: float) -> float:
    """Determine by how many percentage points *return_a* exceeds *return_b*.

    Args:
        return_a: Return of the first investment (percentage points).
        return_b: Return of the second investment (percentage points).
    Returns:
        Out-performance in percentage points (return_a − return_b).
    """

    return calculate_outperformance(return_a, return_b)


@_make_tool
def compute_average_cumulative_tool(entity_name: str, start_year: int, end_year: int) -> Optional[float]:
    """Compute the average cumulative value over multiple fiscal year-ends.

    This helper is a *distractor* — not required for the optimal reasoning path
    but still available to the agent.

    Args:
        entity_name: Name of the entity.
        start_year:  First fiscal year (inclusive).
        end_year:    Last fiscal year (inclusive).
    Returns:
        Average cumulative value if the entity exists, else ``None``.
    """

    return compute_average_cumulative(entity_name, start_year, end_year)


# ---------------------------------------------------------------------------
# Export list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_entities_tool,
    list_entities_by_category_tool,
    resolve_entity_id_tool,
    get_fiscal_year_end_tool,
    get_cumulative_value_by_id_tool,
    calculate_return_percentage_tool,
    calculate_outperformance_tool,
    compute_average_cumulative_tool,  # keep distractor visible
]
