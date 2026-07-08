import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependencies (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # decorator to wrap callables
    from smolagents.models import OpenAIModel  # chat-model wrapper
except ImportError as exc:  # pragma: no cover – evaluation infra will provide it
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – import PUBLIC_TOOLS from our augmented layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_hotel_id,
    get_latest_contract_id,
    get_contract_expiry_year_by_id,
    get_primary_renewal_years,
    add_years,
    list_hotels_by_segment,
    get_contract_start_year,
)

###############################################################################
# Wrap every imported function in a smolagents "tool" so the library can      #
# inspect the signature & docstring and auto-generate the JSON function schema #
###############################################################################

@_make_tool
def get_hotel_id_tool(hotel_name: str) -> int:
    """Return the internal numeric identifier for a hotel.

    Args:
        hotel_name: The exact name of the hotel (case-insensitive).

    Returns:
        A unique integer identifying the hotel in the database.
    """
    return get_hotel_id(hotel_name)


@_make_tool
def get_latest_contract_id_tool(hotel_id: int) -> int:
    """Return the *latest* contract_id for the specified hotel.

    Args:
        hotel_id: Numeric identifier obtained from ``get_hotel_id_tool``.

    Returns:
        The contract_id (integer) corresponding to the contract with the
        greatest expiry_year (ties resolved deterministically).
    """
    return get_latest_contract_id(hotel_id)


@_make_tool
def get_contract_expiry_year_by_id_tool(contract_id: int) -> int:
    """Return the base expiry year (before renewals) of a contract.

    Args:
        contract_id: Identifier produced by ``get_latest_contract_id_tool``.

    Returns:
        Four-digit calendar year representing the contract's original expiry.
    """
    return get_contract_expiry_year_by_id(contract_id)


@_make_tool
def get_primary_renewal_years_tool(contract_id: int) -> int:
    """Return the length, in years, of the *first* renewal term of a contract.

    Args:
        contract_id: Identifier of the contract whose renewal clause is being
            queried.

    Returns:
        Integer number of years in the first renewal term (0 if none).
    """
    return get_primary_renewal_years(contract_id)


@_make_tool
def add_years_tool(start_year: int, delta_years: int) -> int:
    """Add *delta_years* to *start_year* and return the resulting year.

    Args:
        start_year: The calendar year from which to begin (e.g., 2018).
        delta_years: Number of years to add to *start_year* (e.g., 5).

    Returns:
        The calendar year that is *delta_years* after *start_year*.
    """
    return add_years(start_year, delta_years)

###############################################################################
# Supplementary / distraction tools – not required for the optimal trajectory #
###############################################################################

@_make_tool
def list_hotels_by_segment_tool(segment: str) -> List[str]:
    """List hotel names belonging to a particular *segment*.

    Args:
        segment: One of "owned", "leased" or "managed".

    Returns:
        A list of hotel names in the requested segment.
    """
    return list_hotels_by_segment(segment)


@_make_tool
def get_contract_start_year_tool(contract_id: int) -> Optional[int]:
    """Return the *start* year of a contract (usually irrelevant).

    Args:
        contract_id: Identifier of the contract.

    Returns:
        The calendar year the contract began, or ``None`` if unknown.
    """
    return get_contract_start_year(contract_id)

# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all wrapper tools defined above."""

    tool_objects = [
        get_hotel_id_tool,
        get_latest_contract_id_tool,
        get_contract_expiry_year_by_id_tool,
        get_primary_renewal_years_tool,
        add_years_tool,
        # supplemental (noise)
        list_hotels_by_segment_tool,
        get_contract_start_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,  # optimal trajectory uses 5 tool calls
        verbosity_level=20,  # include chain-of-thought in verbose output
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Loews-Hotels contract QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file for agent's reasoning trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional).")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()