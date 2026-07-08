from __future__ import annotations

"""tool_proxy.py
This module exposes the same *domain* functions found in ``tools_augmented.py``
as *smolagents*-compatible tools.  Each wrapper is decorated with
``@_make_tool`` so that the library can automatically generate a JSON schema
for the function signature.  The wrapped tools are collected in the public
``TOOLS`` list, which is what ``agent_runner.py`` imports and feeds to the
LLM agent.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain functions (already implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_legislative_acts,
    list_provisions_for_act,
    list_bonus_depreciation_years_for_provision,
    get_bonus_depreciation_rate,
    # --- distractions -----------------------------------------------------
    get_economic_indicator,
    list_financing_events_for_year,
)

###############################################################################
#                      Tool-wrapper functions                                 #
###############################################################################

@_make_tool
def list_legislative_acts_tool() -> List[Dict[str, Any]]:  # noqa: D401
    """Return *all* legislative acts stored in the synthetic database.

    Returns:
        List[Dict[str, Any]]:  Each dictionary contains the keys ``act_id``,
        ``act_name`` and ``enactment_date``.
    """

    return list_legislative_acts()


@_make_tool
def list_provisions_for_act_tool(act_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """List provisions that belong to a particular legislative act.

    Args:
        act_id (int): Primary-key identifier of the act obtained from
            ``list_legislative_acts_tool``.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``provision_id``, ``act_id``
        and ``provision_title``.
    """

    return list_provisions_for_act(act_id)


@_make_tool
def list_bonus_depreciation_years_for_provision_tool(provision_id: int) -> List[int]:  # noqa: D401,E501
    """Enumerate the calendar years that have bonus-depreciation data.

    Args:
        provision_id (int): Identifier of the provision returned by
            ``list_provisions_for_act_tool``.

    Returns:
        List[int]: Sorted list of four-digit years (e.g. ``[2010, 2011, 2012]``).
    """

    return list_bonus_depreciation_years_for_provision(provision_id)


@_make_tool
def get_bonus_depreciation_rate_tool(provision_id: int, year: int) -> int:  # noqa: D401
    """Retrieve the bonus-depreciation percentage for a given *year*.

    Args:
        provision_id (int): Provision identifier obtained earlier.
        year (int): Calendar year of interest (e.g. ``2012``).

    Returns:
        int: Bonus-depreciation rate expressed as an integer percentage.  For
        example, the function returns ``50`` when the rate is *50 %*.
    """

    return get_bonus_depreciation_rate(provision_id, year)


# ----------------------------  Distraction tools  ---------------------------

@_make_tool
def get_economic_indicator_tool(indicator_name: str, year: int) -> float:  # noqa: D401
    """Return the value of a macro-economic indicator (noise tool).

    Args:
        indicator_name (str): Name of the indicator (e.g. ``"GDP_Growth"``).
        year (int): Four-digit calendar year.

    Returns:
        float: Indicator value for the specified year.
    """

    return get_economic_indicator(indicator_name, year)


@_make_tool
def list_financing_events_for_year_tool(year: int) -> List[Dict[str, Any]]:  # noqa: D401
    """List company financing events that occurred during *year* (noise tool).

    Args:
        year (int): Four-digit calendar year.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``event_id``, ``event_date``,
        ``event_type`` and ``amount_millions``.
    """

    return list_financing_events_for_year(year)


###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    # Core, task-relevant tools
    list_legislative_acts_tool,
    list_provisions_for_act_tool,
    list_bonus_depreciation_years_for_provision_tool,
    get_bonus_depreciation_rate_tool,
    # Distractions (included so the prompt remains truthful)
    get_economic_indicator_tool,
    list_financing_events_for_year_tool,
]
