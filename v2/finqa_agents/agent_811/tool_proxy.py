from __future__ import annotations

"""Proxy module that exposes the *database helper* functions contained in
`tools_augmented.py` as *smolagents*-compatible tools.

The agent_runner.py script simply does::

    from tool_proxy import TOOLS

so all we need to do is:  
1. Wrap every helper we want to expose with the ``@tool`` decorator that ships
   with *smolagents*; this converts a normal Python callable into a structured
   tool the library can advertise to the LLM.  
2. Collect the wrapped callables into the list variable **TOOLS**.

Nothing else is required – *agent_runner.py* will take care of wiring these
objects into a ``ToolCallingAgent``.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_segment_id,
    find_asset_category_id,
    get_useful_life_years,
    compute_absolute_difference,
    list_all_segments,
    get_recent_financials,
)

###############################################################################
# Wrap helpers so that *smolagents* can expose them to the LLM
###############################################################################


@_make_tool
def find_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Return the internal numeric ID of a reporting segment.

    Args:
        segment_name: Literal name of the reporting segment (e.g., "Primary Metals").

    Returns:
        Integer ID that uniquely identifies the requested segment in the
        internal database.
    """
    return find_segment_id(segment_name)


@_make_tool
def find_asset_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal numeric ID of an asset-category label.

    Args:
        category_name: Name of the asset category, for example ``"software"``
            or ``"other_intangible_assets"``.  Case-insensitive.

    Returns:
        Integer ID that uniquely identifies the asset category.
    """
    return find_asset_category_id(category_name)


@_make_tool
def get_useful_life_years_tool(segment_id: int, category_id: int) -> int:  # noqa: D401
    """Fetch the weighted-average useful life for a (segment, category) pair.

    Args:
        segment_id: Numeric ID of the reporting segment (see
            ``find_segment_id_tool``).
        category_id: Numeric ID of the asset category (see
            ``find_asset_category_id_tool``).

    Returns:
        Weighted-average useful life expressed in whole years.
    """
    return get_useful_life_years(segment_id, category_id)


@_make_tool
def compute_absolute_difference_tool(value1: int, value2: int) -> int:  # noqa: D401
    """Compute ``abs(value1 - value2)``.

    Args:
        value1: First integer.
        value2: Second integer.

    Returns:
        Absolute difference between *value1* and *value2*.
    """
    return compute_absolute_difference(value1, value2)


# ---------------------------------------------------------------------------
# Extra / distractor tools (not essential for optimal plan, but we expose them
# so the tool list mirrors the full set available in tools_augmented.py)
# ---------------------------------------------------------------------------


@_make_tool
def list_all_segments_tool() -> List[str]:  # noqa: D401
    """Return the list of every segment name in the database (mostly noise)."""

    return list_all_segments()


@_make_tool
def get_recent_financials_tool(segment_name: str) -> Dict[str, Any]:  # noqa: D401
    """Return one recent year of revenue & profit for *segment_name*.

    Args:
        segment_name: Name of the reporting segment.

    Returns:
        Dict with keys ``fiscal_year``, ``revenue`` and ``profit``.  This
        information is *not* needed for the current question and exists only
        to add distraction.
    """
    return get_recent_financials(segment_name)


# ---------------------------------------------------------------------------
# Public list imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    find_segment_id_tool,
    find_asset_category_id_tool,
    get_useful_life_years_tool,
    compute_absolute_difference_tool,
    # Extras
    list_all_segments_tool,
    get_recent_financials_tool,
]
