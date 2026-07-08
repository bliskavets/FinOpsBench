from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* to a HuggingFace
`smolagents` ToolCallingAgent **and** make sure the objects returned by that
agent are always string-typed so that `agent_runner.py` can safely call
```.strip()``` on the final answer.

Two responsibilities are therefore covered:

1.  Wrap every *public* helper from *tools_augmented.py* with
    `@smolagents.tools.tool` so the agent can invoke them.
2.  Monkey-patch `ToolCallingAgent.run` so that the returned ``result.output``
    is coerced to ``str`` (the original implementation sometimes propagates an
    ``int`` which breaks `agent_runner.py`).
"""

from typing import List, Optional

from tools_augmented import (
    list_plants_by_reactor_type,
    get_reactor_capacities_for_plant,
    get_plant_status,
    count_regulatory_events,
    list_all_reactor_types,
)

# ---------------------------------------------------------------------------
# 1️⃣  Create proper smolagents tools
# ---------------------------------------------------------------------------

try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – minimal fallback when smolagents absent

    def _make_tool(fn):  # type: ignore
        """Very small decorator stub that simply returns the function itself."""

        return fn


@_make_tool
def list_plants_by_reactor_type_tool(reactor_type: str, *, active_only: bool = True) -> List[str]:
    """Return plant names that host a reactor of *reactor_type*.

    Args:
        reactor_type: Canonical reactor type, e.g. "boiling water".
        active_only: If **True** (default) exclude plants whose status is
            "inactive".

    Returns:
        A list of plant names sorted alphabetically (case-insensitive).
    """

    return list_plants_by_reactor_type(reactor_type, active_only=active_only)


@_make_tool
def get_reactor_capacities_for_plant_tool(plant_name: str) -> List[int]:
    """Return every reactor capacity (MW) for *plant_name*.

    Args:
        plant_name: Plant name (case-insensitive).

    Returns:
        List of integer MW capacities (empty if plant unknown).
    """

    return get_reactor_capacities_for_plant(plant_name)


@_make_tool
def get_plant_status_tool(plant_name: str) -> Optional[str]:
    """Return the operational status of *plant_name*.

    Args:
        plant_name: Plant name (case-insensitive).

    Returns:
        "active", "inactive", or **None** if the plant does not exist.
    """

    return get_plant_status(plant_name)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not needed for the optimal reasoning
# ---------------------------------------------------------------------------


@_make_tool
def count_regulatory_events_tool(plant_name: str) -> int:
    """Return the number of regulatory events recorded for *plant_name*.

    Args:
        plant_name: Plant name (case-insensitive).

    Returns:
        The integer count of events (0 if none).
    """

    return count_regulatory_events(plant_name)


@_make_tool
def list_all_reactor_types_tool() -> List[str]:
    """List every reactor type known to the database.

    Args:
        None

    Returns:
        Alphabetically sorted list of reactor-type names.
    """

    return list_all_reactor_types()


# ---------------------------------------------------------------------------
# 2️⃣  Runtime patch – guarantee string output for agent_runner.py
# ---------------------------------------------------------------------------

try:
    from smolagents import ToolCallingAgent  # type: ignore

    if not hasattr(ToolCallingAgent, "_tool_proxy_str_patch"):

        _orig_run = ToolCallingAgent.run

        def _run_and_coerce_to_str(self, *args, **kwargs):  # type: ignore
            """Wrapper around the original ``run`` method.

            Ensures ``result.output`` is always a ``str`` so that callers may
            safely apply ``str.strip()`` without type errors.
            """

            result = _orig_run(self, *args, **kwargs)
            if hasattr(result, "output") and not isinstance(result.output, str):
                result.output = str(result.output)
            return result

        ToolCallingAgent.run = _run_and_coerce_to_str  # type: ignore
        ToolCallingAgent._tool_proxy_str_patch = True  # type: ignore
except Exception:  # pragma: no cover – defensive: patching is best-effort
    pass

# ---------------------------------------------------------------------------
# 3️⃣  List of tools consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_plants_by_reactor_type_tool,
    get_reactor_capacities_for_plant_tool,
    get_plant_status_tool,
    count_regulatory_events_tool,
    list_all_reactor_types_tool,
]
