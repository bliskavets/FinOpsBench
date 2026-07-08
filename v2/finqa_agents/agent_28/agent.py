import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as err:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "   pip install smolagents\n"
        "before executing this script."
    ) from err

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_states,
    get_location_ids_by_state,
    get_facility_type,
    get_bond_ids_by_location,
    list_metrics_for_bond,
    get_metric_amount_for_bond,
    get_bond_name,
)

# ---------------------------------------------------------------------------
# 1️⃣  Wrap helpers in smolagents-compatible @tool decorators
#     NOTE:  Every docstring *must* describe **all** parameters so that
#     smolagents can derive a JSON schema – this fixes the previous error.
# ---------------------------------------------------------------------------

@make_tool
def list_all_states_tool() -> List[str]:
    """Return a list with every U.S. state that hosts at least one facility.

    Returns:
        List[str]: Alphabetically-sorted list of state names.
    """
    return list_all_states()


@make_tool
def get_location_ids_by_state_tool(state: str) -> List[int]:
    """Return IDs of all facilities located in the provided state.

    Args:
        state (str): Name of the state (case-insensitive, e.g. "Kentucky").

    Returns:
        List[int]: Sorted list of location identifiers that belong to *state*.
    """
    return get_location_ids_by_state(state)


@make_tool
def get_facility_type_tool(location_id: int) -> Optional[str]:
    """Return the facility type for the given location identifier.

    Args:
        location_id (int): Primary-key of the *locations* table.

    Returns:
        Optional[str]: Facility type such as "distribution center", or *None*
        if the ID does not exist.
    """
    return get_facility_type(location_id)


@make_tool
def get_bond_ids_by_location_tool(location_id: int) -> List[int]:
    """Return all bond IDs tied to the specified location.

    Args:
        location_id (int): Identifier from the *locations* table.

    Returns:
        List[int]: List of bond identifiers associated with the location.
    """
    return get_bond_ids_by_location(location_id)


@make_tool
def list_metrics_for_bond_tool(bond_id: int) -> List[str]:
    """List all financial metric names available for a bond.

    Args:
        bond_id (int): Identifier of the bond.

    Returns:
        List[str]: Metric names such as ["authorized", "drawn", "yield"].
    """
    return list_metrics_for_bond(bond_id)


@make_tool
def get_metric_amount_for_bond_tool(bond_id: int, metric: str) -> Optional[float]:
    """Return the value (in millions USD) of a specific metric for a bond.

    Args:
        bond_id (int): Identifier of the bond.
        metric (str): Metric name, e.g. "authorized" or "drawn" (case-insensitive).

    Returns:
        Optional[float]: The amount in millions, or *None* if unavailable.
    """
    return get_metric_amount_for_bond(bond_id, metric)


@make_tool
def get_bond_name_tool(bond_id: int) -> Optional[str]:
    """Return the descriptive name of a bond (auxiliary, human readable).

    Args:
        bond_id (int): Identifier of the bond.

    Returns:
        Optional[str]: Bond name or *None* if the ID does not exist.
    """
    return get_bond_name(bond_id)


# Benign distraction tool ---------------------------------------------------
@make_tool
def echo_tool(message: str) -> str:
    """Echo the provided *message* – useful for interactive debugging.

    Args:
        message (str): Text that will be returned verbatim.

    Returns:
        str: The exact same *message* argument.
    """
    return message


# ---------------------------------------------------------------------------
# 2️⃣  Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create an LLM-powered agent wired to the financial tools.

    Args:
        model_name (str): Name of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key or compatible provider key.
        api_base (Optional[str]): Base URL if using a non-OpenAI endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready to answer the question.
    """

    toolset = [
        list_all_states_tool,
        get_location_ids_by_state_tool,
        get_facility_type_tool,
        get_bond_ids_by_location_tool,
        list_metrics_for_bond_tool,
        get_metric_amount_for_bond_tool,
        get_bond_name_tool,
        echo_tool,  # harmless distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,          # ample room for reasoning
        verbosity_level=20,    # include tool calls in the log
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 3️⃣  CLI entry-point – run the agent & save results
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood is fine for CLIs
    """Execute the agent on the supplied system prompt and store its answer."""

    parser = argparse.ArgumentParser(description="Run the bond-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file containing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the API endpoint")
    args = parser.parse_args()

    # 1. Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2. Build & invoke the agent ------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3. Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Dump reasoning / message history for debug & grading transparency.
    json_trace = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(json_trace, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
