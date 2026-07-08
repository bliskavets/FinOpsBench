import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool

# ---------------------------------------------------------------------------
# Domain-specific business-logic imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_projects_with_capacity_event as _get_projects_with_capacity_event,
    get_project_capacity_for_year_event as _get_project_capacity_for_year_event,
    get_average_capacity_for_fuel as _get_average_capacity_for_fuel,
)

###############################################################################
#                              Tool wrappers                                  #
###############################################################################
# We expose thin wrappers around the real functions so that they can be        #
# decorated with @tool.  The decorator inspects the *docstring* to build a     #
# JSON schema, therefore each argument and the return value must be            #
# documented explicitly.                                                       #
###############################################################################


@tool
def get_projects_with_capacity_event_tool(year: int, event_types: List[str]) -> List[str]:
    """Return all projects that recorded *any* of the selected event types in a
    given calendar year.

    Args:
        year: The calendar year to filter on (e.g., ``2010``).
        event_types: A list with one or more event-type strings such as
            ``["acquired", "commercial_ops"]``.  The match is performed in a
            case-insensitive manner.

    Returns:
        A list containing the names of every project that meets the criteria.
    """

    return _get_projects_with_capacity_event(year, event_types)


@tool
def get_project_capacity_for_year_event_tool(project_name: str, year: int, event_types: List[str]) -> int:
    """Return the total megawatt capacity for *one* project that corresponds to
    the specified year/event-type combination.

    Args:
        project_name: The exact name of the project (case is ignored).
        year: Calendar year to consider (e.g., ``2010``).
        event_types: List of event-type strings that should be aggregated—e.g.,
            ``["acquired", "commercial_ops"]``.

    Returns:
        The summed capacity (in MW) recorded for that project.
    """

    return _get_project_capacity_for_year_event(project_name, year, event_types)


@tool
def get_average_capacity_for_fuel_tool(fuel_type: str, year: int = 2010) -> float:
    """Return the *average* capacity per event for the given fuel type.

    Args:
        fuel_type: Fuel category to inspect (e.g., ``"coal"``).
        year: Calendar year whose events should be considered.  Defaults to
            ``2010``.

    Returns:
        The average megawatt capacity (float) across all matching events.
    """

    return _get_average_capacity_for_fuel(fuel_type, year)


###############################################################################
#                       Helper – agent instantiation                          #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to domain tools."""

    tools = [
        get_projects_with_capacity_event_tool,
        get_project_capacity_for_year_event_tool,
        get_average_capacity_for_fuel_tool,  # distraction tool – not essential
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                CLI logic                                    #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the AES-2010 capacity-share agent with tool calling."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the API (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolCallingAgentResult

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [
            (m.model_dump() if hasattr(m, "model_dump") else str(m)) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()