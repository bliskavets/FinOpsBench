import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool
except ImportError as exc:  # pragma: no cover – expected in evaluation image
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n"
        "`pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from our augmented toolset          
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_instrument_id_by_name as _find_instrument_id_by_name,
    get_yearly_maturity as _get_yearly_maturity,
    calculate_difference as _calculate_difference,
    percentage_from_fraction as _percentage_from_fraction,
    get_latest_interest_rate as _get_latest_interest_rate,
    list_hedging_counterparties as _list_hedging_counterparties,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
# ---------------------------------------------------------------------------#
# Each wrapper must expose a docstring that *explicitly* documents every      #
# argument; otherwise smolagents will fail to build the JSON schema required  #
# for function-calling LLMs.                                                  #
###############################################################################

@tool
def find_instrument_id_by_name(keyword: str) -> List[Tuple[int, str, str]]:
    """Search the *instruments* table for rows whose *name* contains
    ``keyword`` (case-insensitive).

    Args:
        keyword (str): A substring (case-insensitive) that should be present in
            the instrument name. For example, ``"consolidated debt"``.

    Returns:
        List[Tuple[int, str, str]]: A list of ``(instrument_id, name, category)``
            tuples matching the search. The list is empty if no match exists.
    """
    return _find_instrument_id_by_name(keyword)


@tool
def get_yearly_maturity(instrument_id: int, year: str) -> int:
    """Return the scheduled maturity amount for a specific *instrument* and *year*.

    Args:
        instrument_id (int): The primary-key ID of the instrument obtained from
            ``find_instrument_id_by_name``.
        year (str): Year label exactly as stored in the DB, e.g. ``"2009"`` or
            ``"2010"``.

    Returns:
        int: Maturity amount in *thousands of USD*.
    """
    return _get_yearly_maturity(instrument_id, year)


@tool
def calculate_difference(previous_value: int, current_value: int) -> int:
    """Compute the arithmetic delta ``current_value − previous_value``.

    Args:
        previous_value (int): Older figure (e.g., 2009 amount).
        current_value (int): Newer figure (e.g., 2010 amount).

    Returns:
        int: The signed difference between the two values.
    """
    return _calculate_difference(previous_value, current_value)


@tool
def percentage_from_fraction(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Convert a fraction into a percentage string truncated to ``decimals`` places.

    Args:
        numerator (int): The numerator of the fraction.
        denominator (int): The denominator of the fraction. Must be non-zero.
        decimals (int, optional): Number of decimal places to *truncate* to. The
            default (and what the task requires) is ``1``.

    Returns:
        str: Percentage formatted like ``"-40.1%"``.
    """
    return _percentage_from_fraction(numerator, denominator, decimals)


# ---------------- Distractor / supplementary tools ------------------------- #

@tool
def get_latest_interest_rate(instrument_id: int, rate_type: str = "fixed") -> float:
    """Retrieve the most recent interest rate for an instrument.

    Args:
        instrument_id (int): ID of the instrument.
        rate_type (str, optional): ``"fixed"`` or ``"floating"``. Defaults to
            ``"fixed"``.

    Returns:
        float: Interest rate expressed as a percentage (e.g., ``5.75``).
    """
    return _get_latest_interest_rate(instrument_id, rate_type)


@tool
def list_hedging_counterparties(instrument_id: int) -> List[str]:
    """List counterparties for hedging contracts tied to an instrument.

    Args:
        instrument_id (int): ID of the instrument.

    Returns:
        List[str]: Unique counterparty names.
    """
    return _list_hedging_counterparties(instrument_id)

###############################################################################
#                        AGENT CONSTRUCTION HELPER                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the declared tools.

    Args:
        model_name (str, optional): OpenAI chat model ID. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): Provider API key.
        api_base (str, optional): Custom base URL for self-hosted deployments.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=[
            find_instrument_id_by_name,
            get_yearly_maturity,
            calculate_difference,
            percentage_from_fraction,
            get_latest_interest_rate,          # distractor
            list_hedging_counterparties,       # distractor
        ],
        model=model,
        max_steps=10,
        verbosity_level=20,  # include tool call traces in result.messages
        return_full_result=True,
    )
    return agent

###############################################################################
#                                 CLI ENTRY                                   #
###############################################################################

def main() -> None:
    """Run the LLM agent using the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # returns smolagents.AgentResult

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()