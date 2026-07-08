from __future__ import annotations

"""tool_proxy.py
This module exposes a list named ``TOOLS`` that contains all the tool
wrapper callables the agent needs.  Each wrapper is decorated with
``@smolagents.tools.tool`` so that *smolagents* can derive a JSON schema
for tool invocation automatically.

The wrappers simply forward the call to the underlying implementation in
``tools_augmented.py`` while providing fully-fledged Google-style
docstrings (with Args / Returns sections) required by *smolagents*’
parser.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *real* domain-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_rsu_position_ids_by_date,
    get_units_for_position,
    get_position_meta,
    get_valuation_ids_for_position,
    get_valuation_details,
    get_latest_usd_valuation_for_position,
    list_all_rsu_types,
    get_average_fair_value_by_type,
)

###############################################################################
# Wrapper functions – only purpose is to expose proper JSON schemas           #
###############################################################################

@_make_tool
def get_rsu_position_ids_by_date_tool(date_iso: str) -> List[int]:
    """Return IDs of all RSU positions outstanding on *date_iso*.

    Args:
        date_iso: ISO-8601 date string (e.g. "2010-10-30").

    Returns:
        A list of integer ``position_id`` values for RSU positions that are
        outstanding on the specified date.
    """
    return get_rsu_position_ids_by_date(date_iso)


@_make_tool
def get_units_for_position_tool(position_id: int) -> Optional[int]:
    """Return the number of RSUs linked to *position_id*.

    Args:
        position_id: Identifier of the RSU position.

    Returns:
        The integer unit count for the given position, or *None* if the
        position does not exist.
    """
    return get_units_for_position(position_id)


@_make_tool
def get_position_meta_tool(position_id: int) -> Optional[Dict[str, str]]:
    """Return meta-information for an RSU position.

    Args:
        position_id: Identifier of the RSU position.

    Returns:
        A dictionary containing ``description``, ``as_of_date`` and
        ``rsu_type`` keys, or *None* if the position is not found.
    """
    return get_position_meta(position_id)


@_make_tool
def get_valuation_ids_for_position_tool(position_id: int) -> List[int]:
    """List every valuation ID linked to *position_id*.

    Args:
        position_id: Identifier of the RSU position.

    Returns:
        A list of integer ``valuation_id`` values associated with the
        position.
    """
    return get_valuation_ids_for_position(position_id)


@_make_tool
def get_valuation_details_tool(valuation_id: int) -> Optional[Dict[str, Any]]:
    """Return details of a valuation record.

    Args:
        valuation_id: Identifier of the valuation entry.

    Returns:
        A dictionary with keys ``rsu_type``, ``valuation_date``,
        ``fair_value_per_share`` and ``currency`` describing the valuation,
        or *None* if the record does not exist.
    """
    return get_valuation_details(valuation_id)


@_make_tool
def get_latest_usd_valuation_for_position_tool(position_id: int) -> Optional[float]:
    """Return the latest USD fair-value-per-share for *position_id*.

    Args:
        position_id: Identifier of the RSU position.

    Returns:
        The most recent USD-denominated fair-value-per-share figure, or
        *None* if no USD valuation is available.
    """
    return get_latest_usd_valuation_for_position(position_id)


# ---------------------------------------------------------------------------
# Supplementary / exploratory wrappers – not required for optimal reasoning
# ---------------------------------------------------------------------------

@_make_tool
def list_all_rsu_types_tool() -> List[str]:
    """Return the distinct ``rsu_type`` values present in the dataset.

    Returns:
        A list of RSU type strings (e.g. ["standard", "performance", …]).
    """
    return list_all_rsu_types()


@_make_tool
def get_average_fair_value_by_type_tool(rsu_type: str) -> Optional[float]:
    """Return the mean USD fair-value-per-share for *rsu_type*.

    Args:
        rsu_type: RSU classification, e.g. "standard".

    Returns:
        The average USD fair-value-per-share for the supplied type, or
        *None* if no USD valuations exist for that type.
    """
    return get_average_fair_value_by_type(rsu_type)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_rsu_position_ids_by_date_tool,
    get_units_for_position_tool,
    get_position_meta_tool,
    get_valuation_ids_for_position_tool,
    get_valuation_details_tool,
    get_latest_usd_valuation_for_position_tool,
    list_all_rsu_types_tool,
    get_average_fair_value_by_type_tool,
]
