from __future__ import annotations

"""Smol-agents *tool proxy*.

This module exposes thin wrapper functions around the helpers implemented in
`tools_augmented.py`.  Each wrapper is decorated with
`smolagents.tools.tool`, which turns the function into a JSON-schema aware
callable that the LLM can invoke at run-time.

Every wrapper **must** have a fully-specified Google-style docstring – the
smol-agents JSON-schema generator validates that *all* parameters appearing in
the function signature are documented.  Omitting a parameter description would
raise `DocstringParsingException`, which is exactly what happened with the
previous version of this file.  The docstrings below therefore list every
argument and the return value explicitly.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_reporting_units_by_segment,
    get_segment_name_for_unit,
    get_impairment_event_dates,
    get_impairment_charge,
    get_remaining_goodwill,
    compute_pre_impairment_goodwill,
    get_total_impairment_for_unit,
)

###############################################################################
# Decorated passthrough wrappers                                               #
###############################################################################


@_make_tool
def list_reporting_units_by_segment_tool(segment_name: str) -> List[str]:
    """Return *all* reporting units that belong to a given operating segment.

    Args:
        segment_name: The exact name of the operating segment (e.g.
            "Resource Industries").

    Returns:
        Alphabetically-sorted list of reporting-unit names that belong to the
        specified segment.
    """

    return list_reporting_units_by_segment(segment_name)


@_make_tool
def get_segment_name_for_unit_tool(unit_name: str) -> str:
    """Return the operating-segment that owns a reporting unit.

    Args:
        unit_name: Human-readable reporting-unit name (e.g.
            "Surface Mining & Technology").

    Returns:
        Name of the operating segment to which *unit_name* belongs.
    """

    return get_segment_name_for_unit(unit_name)


@_make_tool
def get_impairment_event_dates_tool(unit_name: str, only_positive: bool = False) -> List[str]:
    """List impairment-event dates recorded for a reporting unit.

    Args:
        unit_name: Reporting-unit name whose impairment events are requested.
        only_positive: If ``True`` include **only** events whose impairment
            charge was strictly positive; otherwise include all events (zero-
            charge assessments as well).

    Returns:
        Chronologically-sorted list of event dates (ISO-8601 strings).
    """

    return get_impairment_event_dates(unit_name, only_positive)


@_make_tool
def get_impairment_charge_tool(unit_name: str, event_date: str) -> int:
    """Return the goodwill-impairment charge for a specific event.

    Args:
        unit_name: Reporting-unit name.
        event_date: Date of the impairment event in ``YYYY-MM-DD`` format.

    Returns:
        The impairment charge recognised on *event_date* for *unit_name*,
        expressed in **millions of U.S. dollars**.
    """

    return get_impairment_charge(unit_name, event_date)


@_make_tool
def get_remaining_goodwill_tool(unit_name: str, event_date: str) -> int:
    """Return the post-impairment goodwill balance for a specific event.

    Args:
        unit_name: Reporting-unit name.
        event_date: Date of the impairment event in ``YYYY-MM-DD`` format.

    Returns:
        Goodwill remaining **after** the impairment recorded on *event_date*
        (millions of U.S. dollars).
    """

    return get_remaining_goodwill(unit_name, event_date)


@_make_tool
def compute_pre_impairment_goodwill_tool(
    impairment_charge_millions: int, 
    remaining_goodwill_millions: int,
) -> int:
    """Compute goodwill immediately *before* an impairment event.

    Args:
        impairment_charge_millions: The charge recognised as part of the
            impairment (millions USD).
        remaining_goodwill_millions: The goodwill that remained after the
            impairment (millions USD).

    Returns:
        The goodwill balance that existed *prior* to recording the impairment
        (millions USD).
    """

    return compute_pre_impairment_goodwill(impairment_charge_millions, remaining_goodwill_millions)


@_make_tool
def get_total_impairment_for_unit_tool(unit_name: str) -> int:
    """Return the cumulative impairment charges recognised for a reporting unit.

    Args:
        unit_name: Reporting-unit name.

    Returns:
        Sum of all impairment charges ever recognised for *unit_name* (millions
        of U.S. dollars).
    """

    return get_total_impairment_for_unit(unit_name)

###############################################################################
# Public list collected for agent_runner.py                                    #
###############################################################################

TOOLS = [
    list_reporting_units_by_segment_tool,
    get_segment_name_for_unit_tool,
    get_impairment_event_dates_tool,
    get_impairment_charge_tool,
    get_remaining_goodwill_tool,
    compute_pre_impairment_goodwill_tool,
    get_total_impairment_for_unit_tool,
]
