import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation runtime
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_regions,
    list_years_with_deployments_for_region,
    get_ships_deployed,
    get_ship_berth_capacity,
    calculate_percentage_increase,
)

# ---------------------------------------------------------------------------
# Wrap domain functions so that smolagents can expose them to the LLM.  Each
# wrapper MUST contain a docstring with explicit *Args* / *Returns* sections –
# otherwise smolagents will refuse to auto-generate the JSON schema.
# ---------------------------------------------------------------------------


@make_tool
def list_regions_tool() -> List[str]:
    """Return the complete list of region names contained in the database.

    Args:
        None
    Returns:
        A list of region names (strings) ordered alphabetically.
    """

    return list_regions()


@make_tool
def list_years_with_deployments_for_region_tool(region: str) -> List[int]:
    """Return all years in which *region* had at least one ship deployment.

    Args:
        region: Geographic region returned by `list_regions_tool()` (e.g., "Europe").
    Returns:
        A sorted list of integer years (e.g., [2007, 2008, 2011]).
    """

    return list_years_with_deployments_for_region(region)


@make_tool
def get_ships_deployed_tool(region: str, year: int) -> List[str]:
    """Return ship names deployed in *region* during *year*.

    Args:
        region: Geographic region of interest.
        year: Calendar year (e.g., 2007).
    Returns:
        A list of ship names (strings).  If no ships were deployed an empty list is
        returned.
    """

    return get_ships_deployed(region, year)


@make_tool
def get_ship_berth_capacity_tool(ship_name: str) -> int:
    """Return the design berth capacity of *ship_name*.

    Args:
        ship_name: Exact name of the ship (case-sensitive).
    Returns:
        The integer berth capacity of the ship.
    """

    return get_ship_berth_capacity(ship_name)


@make_tool
def calculate_percentage_increase_tool(initial_value: int, final_value: int) -> int:
    """Calculate the percentage increase from *initial_value* to *final_value*.

    Args:
        initial_value: Starting value (must be non-zero).
        final_value:   Ending value.
    Returns:
        The rounded percentage increase as an integer (e.g., 55 for 55 %).
    """

    return calculate_percentage_increase(initial_value, final_value)


TOOLS: List[Tool] = [
    list_regions_tool,
    list_years_with_deployments_for_region_tool,
    get_ships_deployed_tool,
    get_ship_berth_capacity_tool,
    calculate_percentage_increase_tool,
]

# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,           # generous budget for multi-hop reasoning
        verbosity_level=20,     # store chain-of-thought & tool calls for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the berth-growth QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose agent logs")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt supplied by the evaluation harness
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist the outputs
    final_answer = run_result.output.strip()
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": run_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
