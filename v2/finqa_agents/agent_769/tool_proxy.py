from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the *exact* same helper functions that live in
``tools_augmented.py`` but wraps every one of them with the
``@smolagents.tools.tool`` decorator so that HuggingFace’s **smolagents**
runtime can discover, validate and call them via JSON-schema based tool
calling.

The wrapped callables are collected in the list ``TOOLS`` which is what
``agent_runner.py`` imports and feeds to the ``ToolCallingAgent``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_event_types,
    get_event_type_id,
    list_years_for_event_type,
    get_events_for_year_and_type,
    calculate_annual_loss_for_type,
    get_pre_tax_annual_loss,
    accumulate_losses_for_year_range,
)

###############################################################################
# Wrapper functions – each has a Google-style docstring so that *smolagents*
# can infer the JSON schema for arguments and return types automatically.
###############################################################################


@_make_tool
def list_event_types_tool() -> List[str]:
    """Return all event-type names in the synthetic database.

    Returns:
        List[str]: Alphabetically-sorted list of event-type names.
    """

    return list_event_types()


@_make_tool
def get_event_type_id_tool(type_name: str) -> int:
    """Return the numeric primary-key ID for an event type.

    Args:
        type_name (str): Exact name of the event type (e.g. "Natural Catastrophe").

    Returns:
        int: Primary-key identifier for *type_name*.
    """

    return get_event_type_id(type_name)


@_make_tool
def list_years_for_event_type_tool(type_name: str) -> List[int]:
    """List calendar years that contain at least one event of *type_name*.

    Args:
        type_name (str): Event-type name (e.g. "Natural Catastrophe").

    Returns:
        List[int]: Sorted list of calendar years.
    """

    return list_years_for_event_type(type_name)


@_make_tool
def get_events_for_year_and_type_tool(year: int, type_name: str) -> List[Tuple[str, float]]:  # noqa: E501
    """Return individual events and gross losses for *year* & *type_name*.

    Args:
        year (int): Calendar year (e.g. 2011).
        type_name (str): Event type (e.g. "Natural Catastrophe").

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(event_name, gross_loss_millions)``.
    """

    return get_events_for_year_and_type(year, type_name)


@_make_tool
def calculate_annual_loss_for_type_tool(year: int, type_name: str) -> float:
    """Sum gross losses (USD millions) for events of *type_name* in *year*.

    Args:
        year (int): Calendar year of interest.
        type_name (str): Event-type name.

    Returns:
        float: Total gross loss in millions of USD.
    """

    return calculate_annual_loss_for_type(year, type_name)


@_make_tool
def get_pre_tax_annual_loss_tool(year: int) -> float:
    """Fetch the pre-tax catastrophe loss for *year* (USD millions).

    Args:
        year (int): Calendar year of interest.

    Returns:
        float: Pre-tax catastrophe loss in millions of USD.
    """

    return get_pre_tax_annual_loss(year)


@_make_tool
def accumulate_losses_for_year_range_tool(
    start_year: int,
    end_year: int,
    use_pre_tax_table: bool = True,
) -> float:
    """Accumulate catastrophe losses between *start_year* and *end_year*.

    Args:
        start_year (int): First year in range (inclusive).
        end_year (int): Last year in range (inclusive).
        use_pre_tax_table (bool, optional):
            If ``True`` (default) pull figures directly from the *annual_losses*
            table. If ``False``, recompute yearly totals from individual events.

    Returns:
        float: Accumulated losses in millions of USD for the inclusive period.
    """

    return accumulate_losses_for_year_range(start_year, end_year, use_pre_tax_table=use_pre_tax_table)


###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_event_types_tool,
    get_event_type_id_tool,
    list_years_for_event_type_tool,
    get_events_for_year_and_type_tool,
    calculate_annual_loss_for_type_tool,
    get_pre_tax_annual_loss_tool,
    accumulate_losses_for_year_range_tool,
]
