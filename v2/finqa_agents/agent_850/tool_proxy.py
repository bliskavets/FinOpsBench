"""tool_proxy.py – expose the domain-specific helper functions as
*smolagents* tools so that `agent_runner.py` can build a ToolCallingAgent
without importing the larger `agent.py` module.

The wrappers are thin; they merely forward the call to the actual helper
implemented in `tools_augmented.py` but add the structured docstrings needed
by *smolagents* to auto-derive JSON schemas.
"""
from __future__ import annotations

from typing import List, Dict, Any, Tuple, Union, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Actual domain helpers that talk to the SQLite database live here
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_regulation_alias,
    get_regulation_impacts,
    pick_years,
    sum_millions,
    list_regulations_by_category,
    get_total_positive_impact,
)

################################################################################
# Tool wrappers – each decorated with @_make_tool so *smolagents* can register
# them and extract their JSON schemas automatically.
################################################################################


@_make_tool
def resolve_regulation_alias_tool(alias: str) -> int:  # noqa: D401
    """Convert a human-readable *alias* to the internal numeric ID.

    Args:
        alias: Common name or abbreviation of a regulation – e.g. "Dodd-Frank",
            "SOX", etc.  Case-insensitive.

    Returns:
        Integer `regulation_id` used inside the database.
    """
    return resolve_regulation_alias(alias)


@_make_tool
def get_regulation_impacts_tool(
    regulation_id: int, impact_type: str = "negative"
) -> List[List[int]]:  # noqa: D401
    """Fetch all yearly revenue-impact rows for *regulation_id*.

    Args:
        regulation_id: ID returned by `resolve_regulation_alias_tool`.
        impact_type: "negative" or "positive". Default is "negative".

    Returns:
        List of two-item lists ``[[year, amount_millions], …]`` suitable for
        JSON serialisation.
    """
    rows = get_regulation_impacts(regulation_id, impact_type)
    # Convert list[tuple[int,int]] ➜ list[list[int]] so that it is JSON-friendly
    return [[yr, amt] for yr, amt in rows]


@_make_tool
def pick_years_tool(impacts: List[List[int]], years: List[int]) -> List[int]:  # noqa: D401
    """Filter `impacts` so that only the supplied *years* remain.

    Args:
        impacts: Output of `get_regulation_impacts_tool` – list of
            ``[year, amount_millions]``.
        years: Fiscal years to keep (e.g. ``[2011, 2012]``).

    Returns:
        List of the *amount_millions* numbers corresponding to the chosen
        years.
    """
    # Cast sub-lists to tuples for the underlying helper
    tuples: List[Tuple[int, int]] = [tuple(item) for item in impacts]
    return pick_years(tuples, years)


@_make_tool
def sum_millions_tool(values: List[Union[int, float]]) -> float:  # noqa: D401
    """Return the arithmetic sum of the supplied *values*.

    Args:
        values: Numbers (int or float) expressed in millions of USD.

    Returns:
        Total, in millions of USD.
    """
    return sum_millions(values)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not needed for the optimal plan but we
# expose them so the agent has the same toolkit described in the prompt.
# ---------------------------------------------------------------------------


@_make_tool
def list_regulations_by_category_tool(category: str) -> List[Dict[str, Any]]:  # noqa: D401
    """List all regulations that belong to a given *category*.

    Args:
        category: Category string such as "Capital", "Consumer-Protection", …

    Returns:
        A list of dictionaries each containing ``regulation_id``,
        ``formal_name`` and ``enactment_year``.
    """
    return list_regulations_by_category(category)


@_make_tool
def get_total_positive_impact_tool(regulation_id: int) -> int:  # noqa: D401
    """Return the cumulative *positive* revenue impact for a regulation.

    Args:
        regulation_id: Numeric ID of the regulation.

    Returns:
        Sum of *positive* yearly impacts in millions of USD.
    """
    return get_total_positive_impact(regulation_id)


# ---------------------------------------------------------------------------
# The list imported by `agent_runner.py`.  The order is not important but we
# keep a logical grouping: core tools first, then distractors.
# ---------------------------------------------------------------------------
TOOLS = [
    resolve_regulation_alias_tool,
    get_regulation_impacts_tool,
    pick_years_tool,
    sum_millions_tool,
    # — supplementary
    list_regulations_by_category_tool,
    get_total_positive_impact_tool,
]