import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Union

# ---------------------------------------------------------------------------
# External dependency supplied by the evaluation harness                     
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided at evaluation time
    raise ImportError(
        "The 'smolagents' package is required but missing. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py         
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_categories,
    get_category_id,
    list_years_for_category,
    get_obligation_amount,
    convert_thousands_to_millions,
    sum_amounts,
    # Distractors – intentionally exposed to raise level of difficulty
    list_instruments,
    get_latest_quote_price,
)

###############################################################################
# smolagents-compatible wrappers                                              #
###############################################################################


@_make_tool
def list_obligation_categories_tool() -> List[str]:
    """Return every obligation category stored in the finance database."""

    return list_obligation_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a *category name* into its numeric identifier.

    Args:
        category_name: Human-readable category name (case-insensitive), e.g.
            ``"Capital Lease Obligations"``.

    Returns:
        The internal numeric ``id`` of the specified category.
    """

    return get_category_id(category_name)


@_make_tool
def list_years_for_category_tool(category_id: int) -> List[int]:
    """List the fiscal years for which data exists for a given category.

    Args:
        category_id: Internal numeric identifier of the obligation category.

    Returns:
        A list of fiscal years (e.g. ``[2011, 2010]``) sorted in descending
        order.
    """

    return list_years_for_category(category_id)


@_make_tool
def get_obligation_amount_tool(
    category_id: int,
    year: int,
    unit: str = "thousands",
) -> Union[int, float]:
    """Fetch the obligation amount for a particular *category* and *year*.

    Args:
        category_id: Internal numeric identifier returned by
            ``get_category_id_tool``.
        year: Fiscal year for which to retrieve the amount (e.g., ``2011``).
        unit: Either ``"thousands"`` (default – raw figure as stored in the
            DB) or ``"millions"`` (value converted by dividing by 1 000).

    Returns:
        The requested amount expressed in the chosen unit of measure.
    """

    return get_obligation_amount(category_id, year, unit=unit)


@_make_tool
def convert_thousands_to_millions_tool(amount_thousands: Union[int, float]) -> float:
    """Convert *thousands* of USD to *millions* of USD.

    Args:
        amount_thousands: Monetary value expressed in thousands of dollars.

    Returns:
        The same monetary value expressed in millions of dollars.
    """

    return convert_thousands_to_millions(amount_thousands)


@_make_tool
def sum_amounts_tool(amounts: List[Union[int, float]]) -> Union[int, float]:
    """Return the arithmetic sum of numeric *amounts*.

    Args:
        amounts: A list of numbers to be added together.

    Returns:
        The numeric sum of the supplied list.
    """

    return sum_amounts(amounts)

###############################################################################
# Distractor tools (not required for the optimal reasoning path)              #
###############################################################################


@_make_tool
def list_instruments_tool() -> List[Dict[str, Union[int, str, float]]]:
    """Return a list of debt instruments (name, coupon, etc.)."""

    return list_instruments()


@_make_tool
def get_latest_quote_price_tool(instrument_id: int) -> float:
    """Return the latest quoted price for a given *debt instrument*.

    Args:
        instrument_id: Numeric identifier of the instrument as returned by
            ``list_instruments_tool``.

    Returns:
        Latest market price of the specified instrument.
    """

    return get_latest_quote_price(instrument_id)

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to the domain-specific tools."""

    tool_objects = [
        list_obligation_categories_tool,
        get_category_id_tool,
        list_years_for_category_tool,
        get_obligation_amount_tool,
        convert_thousands_to_millions_tool,
        sum_amounts_tool,
        # Distractors – included to increase search space
        list_instruments_tool,
        get_latest_quote_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # emit detailed trace to help debugging
        return_full_result=True,
    )

###############################################################################
# Utility – make JSON-serialisable                                            #
###############################################################################

def _make_json_serialisable(obj: Any) -> Any:  # noqa: ANN401  – generic helper
    """Best-effort conversion so ``json.dumps`` succeeds for arbitrary objects."""

    try:
        json.dumps(obj)
        return obj  # already serialisable
    except TypeError:
        # Fall back to string representation
        return str(obj)

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood
    """Run the LLM agent with the supplied system prompt and store results."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "output": _make_json_serialisable(agent_result.output),
        "messages": [_make_json_serialisable(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()