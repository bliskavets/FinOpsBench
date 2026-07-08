from __future__ import annotations

"""Proxy module that exposes the synthetic-finance helper functions as
*smolagents* compatible tools.

agent_runner.py imports the variable `TOOLS` from this file and passes it to
`ToolCallingAgent`.  Each entry in `TOOLS` **must** be a function decorated
with `smolagents.tools.tool` so the framework can expose it to the LLM in a
structured, JSON-schema compatible way.

The actual business logic lives in `tools_augmented.py`; this file is merely a
thin shim layer.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# --------------------------------------------------------------------------- #
# Import raw helper functions (no smolagents decoration)                      #
# --------------------------------------------------------------------------- #
from tools_augmented import (
    list_events,
    get_event_id,
    list_stock_classes,
    get_class_id,
    get_stage_shares,
    calculate_difference,
    get_region_for_class,
    list_classes_in_region,
    get_total_region_shares,
)

###############################################################################
# Core tool wrappers                                                         #
###############################################################################


@_make_tool
def list_events_tool() -> List[str]:
    """Return the names of **all** corporate events stored in the database."""

    return list_events()


@_make_tool
def get_event_id_tool(event_name: str) -> int:
    """Translate an *event name* into its numeric identifier.

    Args:
        event_name: The name of the corporate event (case-insensitive).

    Returns:
        Integer ID corresponding to the supplied event.
    """

    return get_event_id(event_name)


@_make_tool
def list_stock_classes_tool() -> List[str]:
    """Return the textual names of every stock class contained in the ledger."""

    return list_stock_classes()


@_make_tool
def get_class_id_tool(class_name: str) -> int:
    """Translate a *class name* into its numeric identifier.

    Args:
        class_name: Exact (or case-insensitive) name of the stock class.

    Returns:
        Integer ID for the requested stock class.
    """

    return get_class_id(class_name)


@_make_tool
def get_stage_shares_tool(class_name: str, event_name: str, stage: str) -> int:
    """Return the number of shares for a class at a given event & stage.

    Args:
        class_name: Stock class (e.g. "class usa").
        event_name: Corporate event (e.g. "visa true-up 2008").
        stage: Either "pre" or "post".

    Returns:
        Share count (integer).
    """

    return get_stage_shares(class_name, event_name, stage)


@_make_tool
def calculate_difference_tool(pre_shares: int, post_shares: int) -> int:
    """Compute *pre_shares − post_shares* and return the result.

    Args:
        pre_shares: Share count prior to the event.
        post_shares: Share count after the event.

    Returns:
        Arithmetic difference (positive means a decrease).
    """

    return calculate_difference(pre_shares, post_shares)


@_make_tool
def get_region_for_class_tool(class_name: str) -> str:
    """Return the geographic region associated with the supplied class.

    Args:
        class_name: Stock-class name.

    Returns:
        Region name (string).
    """

    return get_region_for_class(class_name)


@_make_tool
def list_classes_in_region_tool(region: str) -> List[str]:
    """List all stock classes that belong to a specified *region*.

    Args:
        region: Geographic region label (e.g. "europe").

    Returns:
        List of matching stock-class names.
    """

    return list_classes_in_region(region)


@_make_tool
def get_total_region_shares_tool(region: str, event_name: str, stage: str) -> int:
    """Return aggregate shares for **all** classes in a region at an event & stage.

    Args:
        region: Region label (e.g. "north america").
        event_name: Corporate event name.
        stage: Either "pre" or "post".

    Returns:
        Sum of shares (integer).  Zero if none exist.
    """

    return get_total_region_shares(region, event_name, stage)


# --------------------------------------------------------------------------- #
# Public list consumed by agent_runner.py                                     #
# --------------------------------------------------------------------------- #

TOOLS = [
    list_events_tool,
    get_event_id_tool,
    list_stock_classes_tool,
    get_class_id_tool,
    get_stage_shares_tool,
    calculate_difference_tool,
    get_region_for_class_tool,
    list_classes_in_region_tool,
    get_total_region_shares_tool,
]
