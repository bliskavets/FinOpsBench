import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError:  # pragma: no cover – the evaluation harness provides smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    )

# ---------------------------------------------------------------------------
# Domain-specific low-level functions implemented in tools_augmented.py        
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_contract_names,
    get_period_labels_for_contract,
    get_cost_components,
    convert_thousands_to_dollars,
    get_contract_overview,
    list_all_component_types,
)

###############################################################################
#                         LLM-exposed TOOL WRAPPERS                           #
###############################################################################
# NOTE:  The *smolagents* decorator @_tool introspects the docstring to build #
#        a JSON schema for the function.  Therefore **every argument must**   #
#        be documented in an "Args:" section (Google-style) so that schema    #
#        generation does not fail.                                            #
###############################################################################


@_tool
def list_all_contract_names_tool() -> List[str]:
    """Return the names of all contracts stored in the database.

    Returns:
        A list containing every contract name (sorted alphabetically).
    """

    return list_all_contract_names()


@_tool
def get_period_labels_for_contract_tool(contract_name: str) -> List[str]:
    """Return the period labels that have cost data for the given contract.

    Args:
        contract_name: The exact name of the contract whose period labels
            you want to retrieve.

    Returns:
        A list of period label strings, e.g. ``["2018", "2019", "thereafter"]``.
    """

    return get_period_labels_for_contract(contract_name)


@_tool
def get_cost_components_tool(contract_name: str, period_label: str) -> List[Dict[str, int]]:  # type: ignore[type-arg]
    """Return the cost-component dictionaries for a (contract, period) pair.

    Args:
        contract_name: Name of the contract (must match exactly the value
            returned by *list_all_contract_names()*).
        period_label:  Period bucket label, e.g. ``"2021"`` or ``"thereafter"``.

    Returns:
        A list where every element is a dict with keys ``component_type`` and
        ``amount_thousands`` (amounts are expressed *in thousands* of USD).
    """

    return get_cost_components(contract_name, period_label)


@_tool
def convert_thousands_to_dollars_tool(amount_in_thousands: int) -> int:
    """Convert a value expressed *in thousands* to plain dollars.

    Args:
        amount_in_thousands: The amount in *thousands* of USD (e.g., 150 ==> 150,000).

    Returns:
        The equivalent amount in whole USD.
    """

    return convert_thousands_to_dollars(amount_in_thousands)


@_tool
def get_contract_overview_tool(contract_name: str) -> Dict[str, int]:  # type: ignore[type-arg]
    """Return meta-information about a contract.

    Args:
        contract_name: Contract for which to obtain the overview.

    Returns:
        A dictionary with keys ``number_of_periods`` and ``number_of_components``.
    """

    return get_contract_overview(contract_name)


@_tool
def list_all_component_types_tool() -> List[str]:
    """List every distinct cost-component type present in the dataset.

    Returns:
        List of unique ``component_type`` strings.
    """

    return list_all_component_types()

###############################################################################
#                           Agent-construction helper                         #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Chat-model identifier (defaults to ``gpt-3.5-turbo-0613``).
        api_key:     Provider API key.
        api_base:    Optional alternative base URL for the API.

    Returns:
        An initialised ``ToolCallingAgent`` instance ready to run.
    """

    tool_objects: List[Tool] = [
        list_all_contract_names_tool,
        get_period_labels_for_contract_tool,
        get_cost_components_tool,
        convert_thousands_to_dollars_tool,
        get_contract_overview_tool,
        list_all_component_types_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # verbose tracing for debugging
        return_full_result=True,
    )

###############################################################################
#                                   CLI                                       
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the financial-analysis LLM agent with tool support."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternative base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 3️⃣  Run the agent
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    # Store detailed trace for debugging
    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "answer": final_answer,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
