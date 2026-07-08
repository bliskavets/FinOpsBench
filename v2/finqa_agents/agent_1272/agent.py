import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional, Any

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific functions coming from the augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_satellites_by_operator,
    get_yearly_minimum_payment,
    list_year_buckets_for_satellite,
    get_operator_total_minimum_payments,
    get_interest_payment,
    explain_lease_payment_kinds,
)

###############################################################################
# Wrap each toolkit function with the @tool decorator **including type hints**
# The missing return-type annotations were triggering runtime errors; they are
# now provided so that *smolagents* can properly parse the signatures.
###############################################################################

@_tool
def list_satellites_by_operator_tool(operator: str) -> List[Dict[str, Any]]:
    """Return satellites (id & name) whose *operator* matches the input name.

    Args:
        operator: Company / lessee name (case-insensitive)
    Returns:
        A list of objects ``{"id": int, "name": str}``
    """
    return list_satellites_by_operator(operator)


@_tool
def get_yearly_minimum_payment_tool(satellite_id: int, year_bucket: str) -> float:
    """Get the *minimum* lease payment (in thousands) for one satellite & year.

    Args:
        satellite_id: Primary-key identifier from the satellites table.
        year_bucket : Year or period bucket label (e.g. "2019", "thereafter").
    Returns:
        The payment amount as a float (thousands of USD).
    """
    return get_yearly_minimum_payment(satellite_id, year_bucket)


@_tool
def list_year_buckets_for_satellite_tool(satellite_id: int) -> List[str]:
    """List all year / period buckets stored for the given satellite.

    Args:
        satellite_id: Satellite identifier.
    Returns:
        A list of bucket labels (strings).
    """
    return list_year_buckets_for_satellite(satellite_id)


@_tool
def get_operator_total_minimum_payments_tool(operator: str) -> float:
    """Return the disclosed aggregate *minimum* lease payments for an operator.

    Args:
        operator: Company name (case-insensitive).
    Returns:
        The aggregate amount as a float (thousands of USD).
    """
    return get_operator_total_minimum_payments(operator)


# ---------------------------------------------------------------------------
# Distractor / informational tools (not required for the optimal path)
# ---------------------------------------------------------------------------

@_tool
def get_interest_payment_tool(satellite_id: int, year_bucket: str) -> Optional[float]:
    """Retrieve the *interest* component of the payment schedule (if any).

    Args:
        satellite_id: Satellite identifier.
        year_bucket : Year / period bucket.
    Returns:
        The interest payment as float, or ``None`` if absent.
    """
    return get_interest_payment(satellite_id, year_bucket)


@_tool
def explain_lease_payment_kinds_tool() -> str:
    """Explain the difference between 'minimum' and 'interest' lease payments."""
    return explain_lease_payment_kinds()


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents ToolCallingAgent wired to our tool wrappers."""

    tools = [
        list_satellites_by_operator_tool,
        get_yearly_minimum_payment_tool,
        list_year_buckets_for_satellite_tool,
        get_operator_total_minimum_payments_tool,
        get_interest_payment_tool,
        explain_lease_payment_kinds_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser("Run the Dish Network lease-payment QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model id")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL if needed")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump verbose agent output")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
