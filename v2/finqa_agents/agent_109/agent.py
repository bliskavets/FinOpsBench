import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents dependencies (assumed to be present in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required for this script. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_fuel_hedges,
    list_fuel_hedge_contracts,
    get_hedged_gallons,
    calculate_ratio,
    list_recycling_contracts,
    get_counterparty_name,
)

# ---------------------------------------------------------------------------
# Wrap low-level Python functions in *smolagents* tool objects
# ---------------------------------------------------------------------------


@_make_tool
def list_years_with_fuel_hedges_tool() -> List[int]:
    """Return every fiscal year for which at least one diesel fuel-hedge contract exists.

    Returns:
        List[int]: Sorted list of fiscal years (e.g., [2014, 2015, 2016]).
    """

    return list_years_with_fuel_hedges()


@_make_tool
def list_fuel_hedge_contracts_tool(year: int) -> List[str]:
    """Return all diesel fuel-hedge contract IDs for a given fiscal year.

    Args:
        year (int): Fiscal year of interest (e.g., 2014).

    Returns:
        List[str]: Contract identifiers (e.g., ["FH14A", "FH14B"]).
    """

    return list_fuel_hedge_contracts(year)


@_make_tool
def get_hedged_gallons_tool(contract_id: str) -> int:
    """Return number of diesel gallons hedged by the specified contract.

    Args:
        contract_id (str): Fuel-hedge contract identifier (e.g., "FH14A").

    Returns:
        int: Gallons hedged under the contract (e.g., 10000000).
    """

    return get_hedged_gallons(contract_id)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute *numerator / denominator* rounded to the chosen precision.

    Args:
        numerator (float): Value used as the ratio's numerator.
        denominator (float): Value used as the ratio's denominator.
        precision (int, optional): Decimal places for rounding. Defaults to 2.

    Returns:
        float: Rounded ratio.
    """

    return calculate_ratio(numerator, denominator, precision)


# ------------------- Supplementary / distraction tools --------------------


@_make_tool
def list_recycling_contracts_tool(year: int) -> List[str]:
    """Return recycling-commodity hedge contract IDs for the supplied year (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        List[str]: Recycling hedge contract IDs.
    """

    return list_recycling_contracts(year)


@_make_tool
def get_counterparty_name_tool(counterparty_id: str) -> Optional[str]:
    """Return the human-readable name of a counter-party (context only).

    Args:
        counterparty_id (str): Internal counter-party identifier (e.g., "C1").

    Returns:
        Optional[str]: Counter-party name if found, else ``None``.
    """

    return get_counterparty_name(counterparty_id)


# ---------------------------------------------------------------------------
# Helper: build the agent wired with all declared tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* ready for inference.

    Args:
        model_name (str, optional): Underlying chat-model ID. Defaults to OpenAI's *gpt-3.5-turbo-0613*.
        api_key (Optional[str], optional): API key. Required when using OpenAI-compatible endpoints.
        api_base (Optional[str], optional): Custom base URL for the API provider.

    Returns:
        ToolCallingAgent: Configured agent capable of invoking the provided tools.
    """

    tool_objects = [
        list_years_with_fuel_hedges_tool,
        list_fuel_hedge_contracts_tool,
        get_hedged_gallons_tool,
        calculate_ratio_tool,
        list_recycling_contracts_tool,  # distractor
        get_counterparty_name_tool,      # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,          # generous; optimal plan requires only a few calls
        verbosity_level=20,    # propagate reasoning / tool traces
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script, not a library function
    """Run the tool-calling agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the fuel-hedge QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM API (if custom)")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
