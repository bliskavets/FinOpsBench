from __future__ import annotations

"""tool_proxy.py – exposes wrappers around the helper functions defined in
*tools_augmented.py* so that HuggingFace's *smolagents* library can treat them
as callable tools.

Each wrapper is decorated with ``@smolagents.tools.tool`` which inspects the
function signature **and** parses the Google-style docstring to build an
OpenAI-compatible JSON schema.  Therefore every parameter **must** have a
corresponding description under an ``Args:`` section – otherwise
``smolagents`` will raise a ``DocstringParsingException`` at import time.

The list ``TOOLS`` collected at the end of the file is what ``agent_runner.py``
imports and hands to the ``ToolCallingAgent``.
"""

from typing import Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_states,
    get_all_state_tax_windows,
    filter_current_windows,
    get_current_state_tax_window,
    get_examination_events,
    calculate_year_span,
)

###############################################################################
#                              ─── WRAPPERS ───                               #
###############################################################################


@_make_tool
def list_available_states_tool(country_code: str = "US") -> List[str]:
    """Return an alphabetically-sorted list of state names.

    Args:
        country_code: Two-letter ISO country code for which sub-national
            jurisdictions should be returned.  The synthetic dataset only
            contains U.S. data so the default value "US" is appropriate in all
            benchmark queries.

    Returns:
        A list of U.S. state names sorted in ascending alphabetical order.
    """

    return list_available_states(country_code)


@_make_tool
def get_all_state_tax_windows_tool(state_name: str) -> List[List[int]]:
    """Return **all** recorded tax-examination windows for *state_name*.

    Args:
        state_name: Name of the U.S. state (case-insensitive), e.g.
            "mississippi".

    Returns:
        A list whose elements are ``[start_year, end_year, is_current]``.  The
        ``is_current`` flag is returned as ``0`` or ``1`` (integers rather than
        booleans) to avoid JSON-serialisation quirks in certain environments.
    """

    windows = get_all_state_tax_windows(state_name)
    return [[w[0], w[1], int(w[2])] for w in windows]


@_make_tool
def filter_current_windows_tool(windows: List[List[int]]) -> List[List[int]]:
    """Filter *windows* to those that are still open.

    Args:
        windows: Output from :pyfunc:`get_all_state_tax_windows_tool` – a list
            whose items look like ``[start_year, end_year, is_current]``.

    Returns:
        A list of ``[start_year, end_year]`` pairs representing the windows
        that are currently open.
    """

    # Convert the inbound JSON-serialisable lists to tuples with proper types
    as_tuples: List[Tuple[int, int, bool]] = [
        (int(w[0]), int(w[1]), bool(w[2])) for w in windows
    ]
    current = filter_current_windows(as_tuples)
    return [[s, e] for (s, e) in current]


@_make_tool
def get_current_state_tax_window_tool(state_name: str) -> Optional[Dict[str, int]]:
    """Return the first *currently-open* tax window for a state.

    Args:
        state_name: U.S. state whose active tax-examination window is
            requested.

    Returns:
        A dictionary ``{"start_year": int, "end_year": int}`` if an open window
        exists, otherwise ``None``.
    """

    return get_current_state_tax_window(state_name)


@_make_tool
def get_examination_events_tool(state_name: str, event_type: Optional[str] = None) -> List[List[str]]:
    """Return examination events for *state_name* (mostly a distraction).

    Args:
        state_name: State for which event logs are requested.
        event_type: Optional event type filter; if provided, only events whose
            type matches (case-insensitive) are returned.

    Returns:
        A chronologically-sorted list of ``[event_type, event_date]`` pairs.
    """

    events = get_examination_events(state_name, event_type)
    return [[et, dt] for et, dt in events]


@_make_tool
def calculate_year_span_tool(start_year: int, end_year: int) -> int:
    """Compute the span of a tax-examination window in **years**.

    Args:
        start_year: Inclusive first year of the window.
        end_year: Inclusive last year of the window.

    Returns:
        The difference ``end_year − start_year`` expressed in years.
    """

    return calculate_year_span(start_year, end_year)

###############################################################################
#                           ─── TOOL REGISTRY ───                             #
###############################################################################

TOOLS = [
    list_available_states_tool,
    get_all_state_tax_windows_tool,
    filter_current_windows_tool,
    get_current_state_tax_window_tool,
    get_examination_events_tool,
    calculate_year_span_tool,
]
