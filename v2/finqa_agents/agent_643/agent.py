import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError:  # pragma: no cover – evaluation infra must provide the lib
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    )

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_components,
    get_component_value,
    compute_difference,
    get_economic_indicators,
)

###############################################################################
# Re-export the above helpers through the `@tool` decorator so the LLM may     #
# invoke them.  Each docstring **must** contain explicit argument descriptions#
# because *smolagents* parses them to build the JSON schema automatically.    #
###############################################################################

@make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which *any* tax-benefit data exists."""
    return list_available_years()


@make_tool
def list_components_tool() -> List[str]:
    """Return the list of component names tracked for every fiscal year."""
    return list_components()


@make_tool
def get_component_value_tool(year: int, component_name: str) -> float:
    """Look up the numeric value of a component for a particular year.

    Args:
        year: Fiscal year of interest (e.g., ``2012``).
        component_name: The component to fetch (e.g., ``"ending_balance"``).

    Returns:
        The numeric value stored in the database for that (year, component)
        combination.
    """
    return get_component_value(year, component_name)


@make_tool
def compute_difference_tool(a: float, b: float) -> float:
    """Return the arithmetic difference ``a – b``.

    Args:
        a: Minuend (the number from which another is to be subtracted).
        b: Subtrahend (the number that is to be subtracted).

    Returns:
        The result of the subtraction.
    """
    return compute_difference(a, b)


@make_tool
def get_economic_indicators_tool(year: int) -> Dict[str, Any]:
    """Fetch macro-economic indicators for the supplied fiscal year.

    NOTE: These indicators are *not* required for solving the current task
    but are available to the language-model agent, adding background noise.

    Args:
        year: Fiscal year (e.g., ``2011``).

    Returns:
        A dictionary with keys ``gdp_growth``, ``inflation`` and
        ``unemployment_rate``.
    """
    return get_economic_indicators(year)


# ---------------------------------------------------------------------------
# Helper: construct the agent wired to our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* bound to our tool set.

    Args:
        model_name: Identifier of the chat model (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the chosen provider (if required).
        api_base:   Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent``.
    """

    tools: List[Tool] = [
        list_available_years_tool,
        list_components_tool,
        get_component_value_tool,
        compute_difference_tool,
        get_economic_indicators_tool,  # distraction – still exposed
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,            # safeguard – we do not expect many calls
        verbosity_level=0,       # keep output clean during evaluation
        return_full_result=True, # we want traces for debugging
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (OpenAI style)")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON path for the agent's reasoning trace")
    args = parser.parse_args()

    # 1) Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2) Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3) Persist answer & verbose trace
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
