import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fleet_categories,
    list_event_categories,
    get_fleet_category_id,
    get_event_category_id,
    get_event_ids,
    get_event_detail_breakdown,
    get_event_total_count,
    get_total_count_for,
    # –– distractions
    get_average_fleet_age,
    list_aircraft_types_for_event,
)

# ---------------------------------------------------------------------------
# Thin wrappers – each function **must** have Google-style docstrings so that
# the smolagents JSON-schema generator is satisfied.  The previous version
# used NumPy-style docstrings which caused a parsing failure.
# ---------------------------------------------------------------------------


@_tool
def list_fleet_categories_tool() -> List[str]:
    """Return all available fleet category names.

    Returns:
        List[str]: A list like `["mainline", "regional"]`.
    """

    return list_fleet_categories()


@_tool
def list_event_categories_tool() -> List[str]:
    """Return all recognised event category names.

    Returns:
        List[str]: Sorted list of event types such as `["delivery", "retirement", "storage"]`.
    """

    return list_event_categories()


@_tool
def get_fleet_category_id_tool(fleet_name: str) -> int:
    """Translate a fleet name to its internal numeric identifier.

    Args:
        fleet_name (str): The human-readable fleet label, e.g. ``"mainline"``.

    Returns:
        int: Surrogate key used inside the database.
    """

    return get_fleet_category_id(fleet_name)


@_tool
def get_event_category_id_tool(event_name: str) -> int:
    """Translate an event category name to its internal numeric identifier.

    Args:
        event_name (str): Human-readable event label, e.g. ``"delivery"``.

    Returns:
        int: Surrogate key used inside the database.
    """

    return get_event_category_id(event_name)


@_tool
def get_event_ids_tool(year: int, fleet_name: str, event_name: str) -> List[int]:
    """Retrieve internal row-IDs for events matching the supplied filters.

    Args:
        year (int): Calendar year, e.g. ``2016``.
        fleet_name (str): Fleet category such as ``"mainline"``.
        event_name (str): Event type such as ``"delivery"``.

    Returns:
        List[int]: List of primary-keys from the *yearly_events* table.
    """

    return get_event_ids(year, fleet_name, event_name)


@_tool
def get_event_detail_breakdown_tool(event_id: int) -> List[Tuple[str, int]]:
    """Return the aircraft-type breakdown for a given event.

    Args:
        event_id (int): Primary key of a row in *yearly_events*.

    Returns:
        List[Tuple[str, int]]: Tuples of ``(aircraft_type, count)``.
    """

    return get_event_detail_breakdown(event_id)


@_tool
def get_event_total_count_tool(event_id: int) -> int:
    """Aggregate the *count* column for one event.

    Args:
        event_id (int): Primary key of a row in *yearly_events*.

    Returns:
        int: Sum of the ``count`` field across all detail rows.
    """

    return get_event_total_count(event_id)


@_tool
def get_total_count_for_tool(year: int, fleet_name: str, event_name: str) -> int:
    """Convenience wrapper that skips manual aggregation steps.

    Args:
        year (int): Calendar year of interest.
        fleet_name (str): Fleet category, e.g. ``"mainline"``.
        event_name (str): Event category, e.g. ``"delivery"``.

    Returns:
        int: Total aircraft count for the specified combination.
    """

    return get_total_count_for(year, fleet_name, event_name)


# ---------------------------------------------------------------------------
# Distraction tools – they are exposed only to enlarge the action space.
# ---------------------------------------------------------------------------


@_tool
def get_average_fleet_age_tool(fleet_name: str) -> float:
    """Return the (fabricated) average age for the requested fleet.

    Args:
        fleet_name (str): Fleet category name.

    Returns:
        float: Average age in years (irrelevant for the main question).
    """

    return get_average_fleet_age(fleet_name)


@_tool
def list_aircraft_types_for_event_tool(event_id: int) -> List[str]:
    """List distinct aircraft types involved in an event (no counts).

    Args:
        event_id (int): Primary key of a *yearly_events* row.

    Returns:
        List[str]: Alphabetically sorted aircraft type names.
    """

    return list_aircraft_types_for_event(event_id)


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to all tools.

    Args:
        model_name (str): OpenAI chat-model identifier, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str]): OpenAI API key. Falls back to ``OPENAI_API_KEY`` env var.
        api_base (Optional[str]): Custom base URL for OpenAI-compatible endpoints.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    tools: List[Tool] = [
        list_fleet_categories_tool,
        list_event_categories_tool,
        get_fleet_category_id_tool,
        get_event_category_id_tool,
        get_event_ids_tool,
        get_event_detail_breakdown_tool,
        get_event_total_count_tool,
        get_total_count_for_tool,
        # distractions
        get_average_fleet_age_tool,
        list_aircraft_types_for_event_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the fleet-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set via env)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's full reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "final_answer": result.output.strip(),
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
