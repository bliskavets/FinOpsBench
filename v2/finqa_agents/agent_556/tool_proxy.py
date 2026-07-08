from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Exposes the list of *smolagents*-compatible tool wrappers that
``agent_runner.py`` expects under the global name **TOOLS**.

In addition, we patch ``ToolCallingAgent.run`` so that the object returned by
``agent.run()`` *always* carries its ``output`` as a **string**.  The runner
later calls ``.strip()`` on that value; if it were an ``int`` the programme
would crash.  Converting the payload here keeps the public behaviour of the
library intact while satisfying the runner’s assumption.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent as _ToolCallingAgent

from tools_augmented import (
    list_facilities_by_classification as _list_facilities_by_classification,
    get_total_square_footage as _get_total_square_footage,
    list_leased_office_properties as _list_leased_office_properties,
)

###############################################################################
#                              ── Patch section ──                            #
###############################################################################

# Keep reference to the original ``run`` method before monkey-patching.
_original_run = _ToolCallingAgent.run  # type: ignore[attr-defined]


def _patched_run(self: _ToolCallingAgent, *args, **kwargs):  # type: ignore[override]
    """Wrapper around ToolCallingAgent.run that stringifies ``result.output``.

    The runner later invokes ``final_answer.strip()``; ensuring ``output`` is a
    *string* guarantees that method exists irrespective of whether the agent
    (or last tool call) produced an ``int`` or any other primitive type.
    """

    result = _original_run(self, *args, **kwargs)  # delegate to genuine logic
    try:
        if not isinstance(result.output, str):  # convert only when necessary
            result.output = str(result.output)
    except AttributeError:
        # Should not happen, but stay defensive – simply return as obtained.
        pass
    return result


# Apply the monkey-patch once the module is imported.
_ToolCallingAgent.run = _patched_run  # type: ignore[assignment]

###############################################################################
#                          ── Tool-wrapper functions ──                       #
###############################################################################


@_make_tool
def list_facilities_by_classification_tool(classification: str) -> List[str]:
    """Return all facility *locations* that match the given classification.

    Args:
        classification: Facility class such as "distribution", "mixing", or
            "office" (case-insensitive).

    Returns:
        A list of plain location strings (e.g., "waco texas").
    """

    return _list_facilities_by_classification(classification)


@_make_tool
def get_total_square_footage_tool(
    location: str, *, ownership_filter: Optional[str] = None
) -> int:
    """Return the summed square footage for a single facility.

    Args:
        location:        Exact facility name.
        ownership_filter: Optional – either "owned" or "leased".  When omitted,
            *all* units are counted.

    Returns:
        Square footage as an integer.  Unknown locations yield ``0``.
    """

    return _get_total_square_footage(location, ownership_filter)


@_make_tool
def list_leased_office_properties_tool() -> List[Tuple[str, int]]:
    """List office facilities that are *leased*.

    Returns:
        Tuples of ``(location, square_footage)`` for each leased office site.
    """

    return _list_leased_office_properties()


###############################################################################
#                              Public export                                  #
###############################################################################

TOOLS = [
    list_facilities_by_classification_tool,
    get_total_square_footage_tool,
    list_leased_office_properties_tool,
]
