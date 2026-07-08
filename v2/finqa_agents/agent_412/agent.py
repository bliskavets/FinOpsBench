import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementation functions – imported from our own toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_instruments_by_rate_type as _list_instruments_by_rate_type,
    list_instruments_maturing_in as _list_instruments_maturing_in,
    get_payment_for_instrument_year as _get_payment_for_instrument_year,
    aggregate_payments as _aggregate_payments,
    sum_amounts as _sum_amounts,
    compute_ratio as _compute_ratio,
    list_fixed_rate_instruments as _list_fixed_rate_instruments,
    get_average_payment_for_instrument as _get_average_payment_for_instrument,
)

###############################################################################
#   ╭──────────────────────────────────────────────────────────────────────╮   #
#   │  Each wrapper below is decorated with `@make_tool`.  smolagents       │   #
#   │  requires that every wrapped function has explicit **type hints**     │   #
#   │  including a *return* annotation.                                     │   #
#   ╰──────────────────────────────────────────────────────────────────────╯   #
###############################################################################


@make_tool
def list_instruments_by_rate_type(rate_type: str) -> List[str]:
    """Return instrument codes that have the specified rate type.

    Args:
        rate_type: Interest-rate type such as "floating", "fixed" or "zero".

    Returns:
        A list of instrument codes (strings) whose *rate_type* matches the
        supplied value.
    """
    return _list_instruments_by_rate_type(rate_type)


@make_tool
def list_instruments_maturing_in(year: int) -> List[str]:
    """Return instrument codes that mature in the provided calendar year.

    Args:
        year: Four-digit calendar year (e.g. 2016).

    Returns:
        A list of instrument codes (strings) with *maturity_year == year*.
    """
    return _list_instruments_maturing_in(year)


@make_tool
def get_payment_for_instrument_year(instrument_code: str, year: int) -> float:
    """Return the scheduled payment for one instrument in a given year.

    Args:
        instrument_code: Unique identifier of the debt instrument (e.g. "FRN2016").
        year: Calendar year whose payment you want to retrieve.

    Returns:
        Payment amount in **millions of USD** for *instrument_code* in *year*.
    """
    return _get_payment_for_instrument_year(instrument_code, year)


@make_tool
def aggregate_payments(instrument_codes: List[str], year: int) -> float:
    """Sum the scheduled payments for several instruments in one year.

    Args:
        instrument_codes: List of instrument identifiers to include in the sum.
        year: Calendar year whose payments should be aggregated.

    Returns:
        Total payment amount (millions of USD) across all provided instruments
        for the specified year.  Returns 0.0 if none have a payment.
    """
    return _aggregate_payments(instrument_codes, year)


@make_tool
def sum_amounts(amount_list: List[float]) -> float:
    """Return the arithmetic sum of numeric values.

    Args:
        amount_list: A list of numbers (ints or floats).

    Returns:
        The sum as a float.
    """
    return _sum_amounts(amount_list)


@make_tool
def compute_ratio(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator* and round to two decimals.

    Args:
        numerator: Value that goes on the top of the fraction.
        denominator: Value that goes on the bottom of the fraction. Must be non-zero.

    Returns:
        The ratio rounded to two decimal places.
    """
    return _compute_ratio(numerator, denominator)

# ─── Distractor tools (exposed but not required for the optimal path) ────────


@make_tool
def list_fixed_rate_instruments() -> List[str]:
    """Return instrument codes whose rate type is exactly "fixed".

    Args:
        (none)

    Returns:
        A list of fixed-rate instrument codes.
    """
    return _list_fixed_rate_instruments()


@make_tool
def get_average_payment_for_instrument(instrument_code: str) -> float:
    """Return the average payment across all scheduled years for an instrument.

    Args:
        instrument_code: Debt-instrument identifier.

    Returns:
        Mean payment amount (millions of USD) across every year in the
        schedule for the supplied instrument.
    """
    return _get_average_payment_for_instrument(instrument_code)


###############################################################################
# Agent factory
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to every exported tool."""

    tools = [
        list_instruments_by_rate_type,
        list_instruments_maturing_in,
        get_payment_for_instrument_year,
        aggregate_payments,
        sum_amounts,
        compute_ratio,
        list_fixed_rate_instruments,
        get_average_payment_for_instrument,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous budget for multi-hop reasoning
        verbosity_level=20,    # keep the full reasoning chain for debugging
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var OPENAI_API_KEY typically)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base (if using a proxy / Azure)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results -------------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    verbose_dump = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_dump, indent=2))


if __name__ == "__main__":
    main()
