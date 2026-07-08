import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_lessee_id,
    list_units_for_lessee,
    get_contract_id,
    get_minimum_lease_payment,
    get_interest_component,  # distraction tool – not required for the task
)

###############################################################################
# Tool wrappers – every function MUST have full Google-style docstrings so that
# smolagents can auto-generate the JSON schema for function calling.           #
###############################################################################

@make_tool
def get_lessee_id_tool(lessee_name: str) -> int:
    """Return the primary-key identifier of the requested lessee.

    Args:
        lessee_name: Exact name of the lessee (e.g. "Entergy Louisiana").

    Returns:
        The integer *id* of the lessee inside the database.
    """
    return get_lessee_id(lessee_name)


@make_tool
def list_units_for_lessee_tool(lessee_name: str) -> List[str]:
    """List all generating-unit names that belong to a given lessee.

    Args:
        lessee_name: Exact name of the lessee whose units are requested.

    Returns:
        A list of unit names (strings) associated with the lessee.
    """
    return list_units_for_lessee(lessee_name)


@make_tool
def get_contract_id_tool(lessee_name: str, unit_name: str) -> int:
    """Fetch the lease-contract identifier for a (lessee, unit) pair.

    Args:
        lessee_name: Exact name of the lessee (e.g. "Entergy Louisiana").
        unit_name:   Exact name of the generating unit (e.g. "Waterford 3").

    Returns:
        The integer *id* of the lease contract connecting the lessee and unit.
    """
    return get_contract_id(lessee_name, unit_name)


@make_tool
def get_minimum_lease_payment_tool(contract_id: int, payment_year: str) -> int:
    """Return the minimum lease payment for a given contract and year bucket.

    Args:
        contract_id: The primary-key ID of the lease contract.
        payment_year: The schedule bucket to query (e.g. "2004", "total").

    Returns:
        Minimum lease payment amount expressed in *thousands* of USD.
    """
    return get_minimum_lease_payment(contract_id, payment_year)


@make_tool  # decoy – unnecessary for solving the target question
def get_interest_component_tool(contract_id: int, payment_year: str) -> int:
    """Return the interest component of a lease obligation (distractor).

    Args:
        contract_id: The primary-key ID of the lease contract.
        payment_year: The schedule bucket to query (e.g. "2004", "total").

    Returns:
        Interest component amount expressed in *thousands* of USD.
    """
    return get_interest_component(contract_id, payment_year)


###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our finance tools.

    Args:
        model_name: Name of the chat model to use (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the provider (passed straight to smolagents).
        api_base:   Optional custom API base URL.

    Returns:
        A fully configured ToolCallingAgent ready to run.
    """

    tools = [
        get_lessee_id_tool,
        list_units_for_lessee_tool,
        get_contract_id_tool,
        get_minimum_lease_payment_tool,
        get_interest_component_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the tool-enabled LLM agent on the financial scenario.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write the verbose JSON trace")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    concise_answer = result.output.strip()
    verbose_payload = {
        "output": concise_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(concise_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
