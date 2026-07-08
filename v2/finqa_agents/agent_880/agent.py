import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents dependency -----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – library is provided in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "   pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific python functions (implemented in tools_augmented.py) -------
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_property_ids_with_lease_expiring,
    get_property_sqft,
    get_property_name,
    list_cities_with_leases_expiring,
)

# ---------------------------------------------------------------------------
# Wrap raw python functions as *smolagents* tools ---------------------------
# ---------------------------------------------------------------------------


@_tool
def get_property_ids_with_lease_expiring_tool(year: int, lease_type: str = "office") -> List[int]:
    """Return IDs of properties that have a lease of *lease_type* expiring in *year*.

    Args:
        year: Target lease-expiration year (e.g., ``2020``).
        lease_type: Lease category to filter on (default: ``"office"``).

    Returns:
        A list containing the unique *property_id* values of matching leases.
    """
    return get_property_ids_with_lease_expiring(year, lease_type)


@_tool
def get_property_sqft_tool(property_id: int) -> int:
    """Return the occupied square footage of the specified property.

    Args:
        property_id: Primary-key identifier of the property in the database.

    Returns:
        The ``occupied_sqft`` value for that property (integer, square feet).
    """
    return get_property_sqft(property_id)


@_tool
def get_property_name_tool(property_id: int) -> str:
    """Get the human-readable name of a property.

    Args:
        property_id: Primary-key identifier of the property in the database.

    Returns:
        The official name / address string for the property.
    """
    return get_property_name(property_id)


@_tool
def list_cities_with_leases_expiring_tool(year: int) -> List[str]:
    """List cities that have any lease (of any type) expiring in *year*.

    Args:
        year: Calendar year to search for lease expirations.

    Returns:
        A list of city names that have at least one lease expiring that year.
    """
    return list_cities_with_leases_expiring(year)


TOOLS = [
    get_property_ids_with_lease_expiring_tool,
    get_property_sqft_tool,
    get_property_name_tool,
    list_cities_with_leases_expiring_tool,
]

# ---------------------------------------------------------------------------
# Helper – construct agent ---------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our tools.

    Args:
        model_name: The chat-model name (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: Provider API key.
        api_base: Optional non-default base URL for the API.

    Returns:
        A configured ``ToolCallingAgent`` ready for inference.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=8,
        verbosity_level=20,  # include detailed trace for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple runner
    """Run the agent with the given system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the lease-analysis agent using smolagents")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to write the agent's reasoning / tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)

    # ``smolagents`` returns an object with ``output`` & ``messages`` when ``return_full_result=True``
    final_answer = str(result.output).strip()
    trace_messages = str(result.messages)

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps({"messages": trace_messages, "output": final_answer}))


if __name__ == "__main__":
    main()
