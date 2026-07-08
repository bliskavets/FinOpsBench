from __future__ import annotations

"""tool_proxy.py

A thin adapter layer that exposes the helper functions living in
`tools_augmented.py` as *smolagents*-compatible tools.  Each wrapper is
annotated with `@_make_tool`, giving the LLM access to structured tool calls.

`agent_runner.py` imports the list `TOOLS` defined at the bottom of the
module.
"""

from typing import List, Optional, Any

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    get_airline_id,
    list_models_in_airline,
    get_manufacturer_for_model,
    get_spec_for_model,
    compute_average_capacity_for_models,
    list_models_by_manufacturer,
)

# ---------------------------------------------------------------------------
# Wrapper helpers → tools
# ---------------------------------------------------------------------------


@_make_tool
def get_airline_id_tool(airline_name: str) -> Optional[int]:
    """Return the internal numeric identifier for the supplied airline name.

    Args:
        airline_name: Full, human-readable airline name (e.g. "American Airlines").

    Returns:
        The primary-key *id* from the ``airlines`` table if the carrier exists;
        otherwise ``None``.
    """

    return get_airline_id(airline_name)


@_make_tool
def list_models_in_airline_tool(airline_name: str) -> List[str]:
    """List aircraft model names that appear in an airline's fleet.

    Args:
        airline_name: Name of the airline whose fleet should be inspected.

    Returns:
        A list of distinct aircraft model names (strings).  Each name appears
        at most once regardless of how many frames of that model are in the
        fleet.  If the airline is unknown an empty list is returned.
    """

    return list_models_in_airline(airline_name)


@_make_tool
def get_manufacturer_for_model_tool(model_name: str) -> Optional[str]:
    """Fetch the manufacturer responsible for a particular aircraft model.

    Args:
        model_name: Aircraft model name (e.g. "Airbus A321").

    Returns:
        The manufacturer's name (e.g. "Airbus", "Boeing") or ``None`` if the
        model cannot be found in the database.
    """

    return get_manufacturer_for_model(model_name)


@_make_tool
def get_spec_for_model_tool(model_name: str, spec_key: str) -> Optional[Any]:
    """Retrieve a technical specification value for an aircraft model.

    Args:
        model_name: Aircraft model name, e.g. "Boeing 777-300ER".
        spec_key: Name of the specification to fetch (e.g. "avg_seating_capacity").

    Returns:
        The specification value as a string, or ``None`` if either the model or
        the specification key is absent.
    """

    return get_spec_for_model(model_name, spec_key)


@_make_tool
def compute_average_capacity_for_models_tool(model_names: List[str]) -> Optional[int]:
    """Compute the mean *average seating capacity* across several aircraft models.

    Args:
        model_names: Sequence of aircraft model names whose ``avg_seating_capacity``
            specs should be averaged.

    Returns:
        The arithmetic mean (rounded to the nearest integer) of the capacities
        if at least one model has that spec; otherwise ``None``.
    """

    return compute_average_capacity_for_models(model_names)


@_make_tool
def list_models_by_manufacturer_tool(manufacturer_name: str) -> List[str]:
    """Return every aircraft model produced by a given manufacturer.

    Args:
        manufacturer_name: Name of the manufacturer to query (case-insensitive).

    Returns:
        Sorted list of model names built by the specified manufacturer.  The
        list is global – it is *not* filtered by airline ownership.
    """

    return list_models_by_manufacturer(manufacturer_name)


# ---------------------------------------------------------------------------
# Public list of tools expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    get_airline_id_tool,
    list_models_in_airline_tool,
    get_manufacturer_for_model_tool,
    get_spec_for_model_tool,
    compute_average_capacity_for_models_tool,
    list_models_by_manufacturer_tool,
]
