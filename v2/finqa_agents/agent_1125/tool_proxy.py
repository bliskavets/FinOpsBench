from __future__ import annotations

"""tool_proxy.py – bridges *tools_augmented.py* with **smolagents**.

This file exposes the *same* set of callable tools that exist in
``tools_augmented.py`` but wraps each one with the ``@_make_tool`` decorator
required by the **smolagents** framework.  The wrapped callables are collected
in the ``TOOLS`` list, which is imported by ``agent_runner.py``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_movement_types,
    resolve_movement_type_id,
    get_award_movement_shares,
    list_available_years,
    list_price_metrics,
    get_price_metric,
    fetch_misc_note,
    random_misc_notes,
)

###############################################################################
# Core tools (essential to solve the task)
###############################################################################


@_make_tool
def list_movement_types_tool() -> List[tuple]:
    """Return every movement type defined in the synthetic finance database.

    Returns:
        A list where each element is a tuple ``(id, code)``, for example
        ``(5, "vested")``.
    """

    return list_movement_types()


@_make_tool
def resolve_movement_type_id_tool(code: str) -> Optional[int]:
    """Translate a *movement-type* code into its numeric identifier.

    Args:
        code: Textual movement code such as ``"vested"``.

    Returns:
        The corresponding integer id if the code exists; otherwise ``None``.
    """

    return resolve_movement_type_id(code)


@_make_tool
def get_award_movement_shares_tool(year: int, movement_type_id: int) -> int:
    """Return the *absolute* number of shares for a given movement & year.

    Args:
        year: Fiscal year of interest (e.g. ``2009``).
        movement_type_id: Numeric id obtained from
            :pyfunc:`resolve_movement_type_id_tool`.

    Returns:
        The absolute share count (always non-negative).
    """

    return get_award_movement_shares(year, movement_type_id)


@_make_tool
def list_available_years_tool() -> List[int]:
    """List all fiscal years for which award-movement data exists."""

    return list_available_years()


@_make_tool
def list_price_metrics_tool(year: int) -> List[str]:
    """Return the names of every price metric stored for *year*.

    Args:
        year: Fiscal year (e.g. ``2009``).

    Returns:
        A list of metric identifiers such as ``["wa_mv_vesting"]``.
    """

    return list_price_metrics(year)


@_make_tool
def get_price_metric_tool(year: int, metric: str) -> float:
    """Fetch the numeric value of a specified price metric.

    Args:
        year: Fiscal year (e.g. ``2009``).
        metric: Metric name (e.g. ``"wa_mv_vesting"``).

    Returns:
        The metric value as a ``float``.
    """

    return get_price_metric(year, metric)

###############################################################################
# Supplementary / distraction tools (not required for the optimal answer)
###############################################################################


@_make_tool
def fetch_misc_note_tool(note_id: int) -> str:
    """Retrieve an arbitrary *misc* note (pure distraction).

    Args:
        note_id: Identifier of the note to fetch.

    Returns:
        The text of the note, or an empty string if it does not exist.
    """

    return fetch_misc_note(note_id)


@_make_tool
def random_misc_notes_tool(limit: int = 5) -> List[str]:
    """Return up to *limit* random notes from the noise table.

    Args:
        limit: Maximum number of notes to return (1–10).

    Returns:
        A list containing random note strings.
    """

    return random_misc_notes(limit)

###############################################################################
# Public registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_movement_types_tool,
    resolve_movement_type_id_tool,
    get_award_movement_shares_tool,
    list_available_years_tool,
    list_price_metrics_tool,
    get_price_metric_tool,
    fetch_misc_note_tool,
    random_misc_notes_tool,
]
