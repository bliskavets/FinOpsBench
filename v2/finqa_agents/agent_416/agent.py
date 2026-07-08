import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool  # decorator helper
except ImportError as exc:  # pragma: no cover – will be installed in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n        `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific callables that we expose to the LLM (import from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_maturity_categories,
    list_year_labels_in_category,
    get_year_sequence_index,
    get_debt_maturity_amount,
    list_all_instruments,          # decoy – not required for correct answer
    get_instrument_interest_rate,  # decoy
    sample_hedging_contracts,      # decoy
)

###############################################################################
# Wrap raw functions as *smolagents* tools                                    #
###############################################################################

@_make_tool
def list_maturity_categories_tool() -> List[str]:
    """Return textual names of maturity-schedule categories.

    Returns:
        A list of textual category names such as ``["scheduled", "aggregate"]``.
    """
    return list_maturity_categories()


@_make_tool
def list_year_labels_in_category_tool(category_name: str) -> List[str]:
    """Return chronologically ordered year-labels for the given category.

    Args:
        category_name: The name of the maturity-schedule category (e.g., ``"scheduled"``).

    Returns:
        A list of year labels ordered by sequence index, for example
        ``["2008", "2009", "2010"]``.
    """
    return list_year_labels_in_category(category_name)


@_make_tool
def get_year_sequence_index_tool(year_label: str) -> int:
    """Return the chronological index (1-based) of the provided year label.

    Args:
        year_label: Calendar year label for which the sequence index is requested
                     (e.g., ``"2009"``).

    Returns:
        Integer sequence number where ``1`` represents the earliest disclosed
        year bucket.
    """
    return get_year_sequence_index(year_label)


@_make_tool
def get_debt_maturity_amount_tool(year_label: str) -> int:
    """Return the scheduled cash payment (in thousands) for a year label.

    Args:
        year_label: Calendar year label (e.g., ``"2008"``).

    Returns:
        Scheduled payment amount expressed in *thousands* of USD.
    """
    return get_debt_maturity_amount(year_label)

# -------------------- Distraction / noise tools -----------------------------

@_make_tool
def list_all_instruments_tool() -> List[str]:
    """List descriptive names of individual debt instruments (noise).

    Returns:
        A list of instrument names.
    """
    return list_all_instruments()


@_make_tool
def get_instrument_interest_rate_tool(instrument_name: str) -> float:
    """Return the coupon / interest rate for a named instrument (noise).

    Args:
        instrument_name: Exact descriptive name of the instrument as returned by
            :pyfunc:`list_all_instruments_tool`.

    Returns:
        The instrument's interest rate expressed as a floating-point percentage.
    """
    return get_instrument_interest_rate(instrument_name)


@_make_tool
def sample_hedging_contracts_tool(limit: int = 3) -> List[Dict[str, Any]]:
    """Return a random subset of hedging contracts (noise).

    Args:
        limit: Maximum number of contracts to return.

    Returns:
        A list with up to *limit* contract dictionaries containing keys
        ``contract_id``, ``counterparty``, ``notional`` and ``maturity``.
    """
    return sample_hedging_contracts(limit)

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to our domain tools and chosen LLM.

    Args:
        model_name: LLM model identifier compatible with the OpenAI Chat API.
        api_key:    API key for authentication (``None`` if handled via env-var).
        api_base:   Optional non-default API base URL.

    Returns:
        An initialised :class:`smolagents.ToolCallingAgent` instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tool_objects = [
        list_maturity_categories_tool,
        list_year_labels_in_category_tool,
        get_year_sequence_index_tool,
        get_debt_maturity_amount_tool,
        # --- noise tools ---------------------------------------------------
        list_all_instruments_tool,
        get_instrument_interest_rate_tool,
        sample_hedging_contracts_tool,
    ]

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    """Run the LLM-powered agent and store both its answer and the full trace."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name compatible with OpenAI API")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the API endpoint")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke agent ---------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": agent_result.output,
        "messages": agent_result.messages,  # conversation incl. tool calls
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()