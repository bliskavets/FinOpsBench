"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
A thin *adapter* that exposes the low-level helpers defined in tools_augmented.py
through HuggingFace’s *smolagents* `@tool` decorator so that they can be invoked
by an LLM-driven `ToolCallingAgent` (see agent_runner.py).

The actual business logic **lives entirely** in tools_augmented.py – this file
merely wraps those functions and registers them in the TOOLS list that
agent_runner.py imports.
"""

from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export the real implementations from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_segment_alias,
    fetch_revenue,
    fetch_total_revenue,
    compute_percentage,
    list_segments_by_category,
    latest_year_with_data,
)

###############################################################################
# Primary tools required for the optimal reasoning path                       #
###############################################################################


@_make_tool
def resolve_segment_alias_tool(alias: str) -> int:  # noqa: D401 – simple wrapper
    """Return the *segment_id* that corresponds to the supplied alias.

    Args:
        alias: Human-readable segment name or alias (e.g., "gfs", "global financial solutions").

    Returns:
        The integer ``segment_id`` that uniquely identifies the segment inside the database.
    """

    return resolve_segment_alias(alias)


@_make_tool
def fetch_revenue_tool(segment_id: int, year: int) -> float:
    """Return the revenue (in millions of USD) for a given segment and year.

    Args:
        segment_id: Primary-key identifier of the segment (see ``resolve_segment_alias_tool``).
        year: Fiscal year for which revenue is requested (e.g., 2017).

    Returns:
        Revenue in *millions* of USD for that ``(segment_id, year)`` pair.
    """

    return fetch_revenue(segment_id, year)


@_make_tool
def fetch_total_revenue_tool(year: int) -> float:
    """Return the company-wide *total* consolidated revenues for a given year.

    Args:
        year: Fiscal year of interest (e.g., 2017).

    Returns:
        Total consolidated revenues in *millions* of USD for the specified year.
    """

    return fetch_total_revenue(year)


@_make_tool
def compute_percentage_tool(
    part: float,
    whole: float,
    decimals: int = 0,
    include_symbol: bool = True,
) -> str:
    """Compute what percentage *part* represents of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value.
        decimals: Number of decimal places to retain (default 0 → nearest int).
        include_symbol: When ``True`` (default) appends a "%" symbol to the result.

    Returns:
        The formatted percentage string (e.g., "45%" or "45.2%" depending on parameters).
    """

    return compute_percentage(part, whole, decimals, include_symbol)

###############################################################################
# Supplementary / distraction tools – *not required* for the optimal answer  #
###############################################################################


@_make_tool
def list_segments_by_category_tool(category: str) -> List[str]:
    """List segment names that belong to the specified category.

    Args:
        category: Category label stored in the database (e.g., "core").

    Returns:
        A list of segment names that fall under the given category.
    """

    return list_segments_by_category(category)


@_make_tool
def latest_year_with_data_tool(segment_id: int) -> int:
    """Return the most recent fiscal year for which a segment has revenue data.

    Args:
        segment_id: Primary-key identifier of the segment.

    Returns:
        The latest year (integer) present in the ``financials`` table for the segment.
    """

    return latest_year_with_data(segment_id)

###############################################################################
# Registry consumed by *agent_runner.py*                                     #
###############################################################################

TOOLS = [
    resolve_segment_alias_tool,
    fetch_revenue_tool,
    fetch_total_revenue_tool,
    compute_percentage_tool,
    # ---------------------------------------------------------------------
    # Extras (do not influence the optimal reasoning path but are available)
    # ---------------------------------------------------------------------
    list_segments_by_category_tool,
    latest_year_with_data_tool,
]
