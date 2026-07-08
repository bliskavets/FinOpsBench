from __future__ import annotations

"""tool_proxy.py – exposes database helper functions as *smolagents* tools.

Each wrapper is decorated with `@_make_tool`, which lets the HuggingFace
*smolagents* library auto-generate JSON schemas so the LLM can invoke the
functions programmatically.  All wrapped callables are gathered in `TOOLS`,
which is what `agent_runner.py` imports.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level helpers imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_units,
    find_unit_id,
    get_percentage_by_unit_id,
    compute_ratio,
    get_channel_breakdown,
    get_total_percentage_for_year,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################


@_make_tool
def list_all_units_tool() -> List[str]:
    """Return every strategic-merchandise unit name stored in the database."""

    return list_all_units()


@_make_tool
def find_unit_id_tool(unit_name: str) -> int:
    """Translate a human-readable unit name to its internal numeric *unit_id*.

    Args:
        unit_name: The strategic-merchandise unit, e.g. "grocery".

    Returns:
        The primary-key identifier used by the database for that unit.
    """

    return find_unit_id(unit_name)


@_make_tool
def get_percentage_by_unit_id_tool(unit_id: int, fiscal_year: int) -> float:
    """Fetch the net-sales percentage for a unit in a given fiscal year.

    Args:
        unit_id: Identifier obtained via ``find_unit_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. 2018).

    Returns:
        The percentage value, such as ``56.0``.
    """

    return get_percentage_by_unit_id(unit_id, fiscal_year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Return the ratio *numerator / denominator*.

    Args:
        numerator: Dividend in the ratio.
        denominator: Divisor in the ratio. Must be non-zero.

    Returns:
        The resulting ratio.
    """

    return compute_ratio(numerator, denominator)


# --------------------------- Supplementary / decoy ---------------------------


@_make_tool
def get_channel_breakdown_tool(unit_name: str, fiscal_year: int) -> Dict[str, float]:
    """Return the in-store vs online split for a unit in a fiscal year (decoy).

    Args:
        unit_name: Strategic-merchandise unit name.
        fiscal_year: Four-digit fiscal year, e.g. 2018.

    Returns:
        Mapping ``{"in-store": float, "online": float}``.
    """

    return get_channel_breakdown(unit_name, fiscal_year)


@_make_tool
def get_total_percentage_for_year_tool(fiscal_year: int) -> float:
    """Return the sum of all unit percentages for a fiscal year (sanity / decoy).

    Args:
        fiscal_year: The fiscal year whose totals should be aggregated (e.g. 2018).

    Returns:
        The summed percentage across all strategic units for *fiscal_year*.
    """

    return get_total_percentage_for_year(fiscal_year)


###############################################################################
#                              TOOL REGISTRY                                  #
###############################################################################

TOOLS = [
    list_all_units_tool,
    find_unit_id_tool,
    get_percentage_by_unit_id_tool,
    compute_ratio_tool,
    # decoys
    get_channel_breakdown_tool,
    get_total_percentage_for_year_tool,
]