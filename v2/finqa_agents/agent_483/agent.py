import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – provided by evaluation harness
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain specific helpers (database abstractions)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_year_id,
    find_scenario_type_id,
    fetch_impact_musd,
    compute_ratio,
    list_all_scenario_types,
    fetch_fx_impact_example,
)

###############################################################################
#                         Tool-wrapper definitions                            #
###############################################################################


@_tool
def find_year_id_tool(calendar_year: int) -> int:
    """Return the internal *year_id* surrogate key for a calendar year.

    Args:
        calendar_year: Four-digit calendar year (e.g. 2018).

    Returns:
        Integer primary-key corresponding to the supplied year.
    """
    return find_year_id(calendar_year)


@_tool
def find_scenario_type_id_tool(driver: str, magnitude_pct: int, direction: str) -> int:
    """Return the identifier for a given risk scenario.

    Args:
        driver: Risk driver (e.g. "interest_rate").
        magnitude_pct: Magnitude of the shock expressed as a percentage (e.g. 10).
        direction: Direction of the shock (e.g. "increase" or "decrease").

    Returns:
        scenario_type_id matching the provided attributes.
    """
    return find_scenario_type_id(driver, magnitude_pct, direction)


@_tool
def fetch_impact_musd_tool(year_id: int, scenario_type_id: int) -> float:
    """Fetch the recorded impact for a (year, scenario) pair.

    Args:
        year_id: Surrogate key returned by ``find_year_id_tool``.
        scenario_type_id: Surrogate key returned by ``find_scenario_type_id_tool``.

    Returns:
        Impact on fair-market value in millions of USD.
    """
    return fetch_impact_musd(year_id, scenario_type_id)


@_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 1) -> float:
    """Compute *numerator ÷ denominator* rounded to ``precision`` places.

    Args:
        numerator: Value to appear in the numerator of the fraction.
        denominator: Value to appear in the denominator of the fraction.
        precision: Number of decimal places to round the result to (default 1).

    Returns:
        Rounded ratio.
    """
    return compute_ratio(numerator, denominator, precision)

###############################################################################
#                Optional / exploratory (decoy) tool wrappers                #
###############################################################################


@_tool
def list_all_scenario_types_tool() -> List[Dict[str, str]]:
    """List metadata for every scenario type in the database.

    Returns:
        A list of dictionaries, each describing a scenario type.
    """
    return list_all_scenario_types()


@_tool
def fetch_fx_impact_example_tool(year: int, direction: str = "strengthen") -> float:
    """Return an illustrative FX impact (irrelevant to the main task).

    Args:
        year: Calendar year of interest (e.g. 2018).
        direction: FX move direction, "strengthen" or "weaken" (default "strengthen").

    Returns:
        Impact on operating income in millions of USD (synthetic, decoy value).
    """
    return fetch_fx_impact_example(year, direction)


###############################################################################
#                            Agent construction                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to all tool wrappers.

    Args:
        model_name: Hugging-face / OpenAI chat-model identifier.
        api_key: API key for the LLM provider (if required).
        api_base: Custom base-URL for the LLM endpoint (optional).

    Returns:
        Configured ``ToolCallingAgent`` instance ready for inference.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools: List[Tool] = [
        find_year_id_tool,
        find_scenario_type_id_tool,
        fetch_impact_musd_tool,
        compute_ratio_tool,
        # Exploratory / decoy tools
        list_all_scenario_types_tool,
        fetch_fx_impact_example_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # increase for deeper traces
        return_full_result=True,
    )


###############################################################################
#                               CLI wrapper                                   #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for the backend LLM")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if required)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM endpoint (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt from disk
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and invoke it
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist a verbose trace for debugging / evaluation
    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()