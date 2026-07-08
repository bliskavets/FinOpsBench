from __future__ import annotations

"""tool_proxy.py

Expose the helper functions defined in *tools_augmented.py* as smolagents
callable tools.  The public variable `TOOLS` is imported by *agent_runner.py*
and **must** contain only functions decorated with `@_make_tool`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers – the actual business logic lives in this module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_year_id,
    get_average_spot_rate_by_year_id,
    calculate_percentage_change,
    get_hydrology_index,
)

# ---------------------------------------------------------------------------
# Decorated wrappers – every helper is wrapped so the LLM can invoke it
# ---------------------------------------------------------------------------


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return **all** calendar years for which *any* information exists.

    Returns:
        List[int]: Sorted list of calendar years present in the synthetic
        database.
    """

    return list_available_years()


@_make_tool
def get_year_id_tool(note_contains: str) -> Optional[int]:
    """Locate the internal ``year_id`` whose *note* contains a substring.

    Args:
        note_contains: Substring to look for inside the text *note* that
            describes each year (e.g. "2015").

    Returns:
        Optional[int]: Matching ``year_id`` if found, otherwise ``None``.
    """

    return get_year_id(note_contains)


@_make_tool
def get_average_spot_rate_by_year_id_tool(year_id: int) -> Optional[float]:
    """Fetch the average spot-market price (R$/MWh) for a given *year_id*.

    Args:
        year_id: Internal identifier of the calendar year whose average spot
            rate is requested.

    Returns:
        Optional[float]: Average spot rate, or ``None`` if the data is
        missing for that year.
    """

    return get_average_spot_rate_by_year_id(year_id)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> str:
    """Compute the rounded percentage change from *start_value* → *end_value*.

    Args:
        start_value: Initial numeric value (denominator of the percentage-change
            calculation).
        end_value: Final numeric value (numerator of the percentage-change
            calculation).

    Returns:
        str: Percentage change rounded to the nearest integer and suffixed with
        a percent sign, e.g. "-67%" or "12%".
    """

    return calculate_percentage_change(start_value, end_value)


@_make_tool
def get_hydrology_index_tool(year: int, subsystem: str) -> Optional[float]:
    """Return a (fictitious) hydrology index for the given year & subsystem.

    This information is *not* required to answer the main question, but is
    provided to mirror the full surface of available tools.

    Args:
        year: Calendar year of interest.
        subsystem: Name of the Brazilian grid subsystem (e.g. "South").

    Returns:
        Optional[float]: Hydrology index if present, otherwise ``None``.
    """

    return get_hydrology_index(year, subsystem)


# ---------------------------------------------------------------------------
# Public registry – consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    get_year_id_tool,
    get_average_spot_rate_by_year_id_tool,
    calculate_percentage_change_tool,
    get_hydrology_index_tool,  # supplementary / distraction tool
]
