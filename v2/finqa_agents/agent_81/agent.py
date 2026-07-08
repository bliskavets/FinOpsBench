import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# smolagents dependencies
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the eval environment must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Import the domain-specific tool implementations (augmented version)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_opening_balance,
    list_valuation_events,
    sum_event_amounts,
    calculate_percentage_change,
    format_percentage,
    get_pension_asset_value,
    get_market_index_close,
)

###############################################################################
#                           LLM-exposed tool wrappers                         #
###############################################################################
# NOTE:  The @make_tool decorator inspects a function’s docstring in order to
#        auto-generate a JSON schema describing its parameters.  Therefore the
#        docstring **must** include an "Args:" section with every argument
#        explicitly documented.  Omitting any argument will raise a
#        DocstringParsingException at import time (the exact failure observed
#        previously for calculate_percentage_change_tool).
###############################################################################


@make_tool
def get_opening_balance_tool(year: int) -> int:  # noqa: D401 – thin wrapper
    """Return the valuation-allowance opening balance for *year*.

    Args:
        year: Calendar year expressed as an integer (e.g. ``2010``).

    Returns:
        The opening balance (integer amount) recorded on ``1-Jan-{year}``.
    """
    return get_opening_balance(year)


@make_tool
def list_valuation_events_tool(
    start_date: str, end_date: str, category: Optional[str] = None
) -> List[Dict[str, Any]]:
    """List valuation-allowance events in a date interval.

    Args:
        start_date: Inclusive lower-bound date in ``YYYY-MM-DD`` format.
        end_date:   Inclusive upper-bound date in ``YYYY-MM-DD`` format.
        category:   Optional exact match on the ``category`` column
                     (e.g. ``"INCREASE"`` or ``"DECREASE"``).

    Returns:
        A list of dictionaries.  Keys: ``id``, ``event_date``, ``amount``,
        ``description``, ``category``.
    """
    return list_valuation_events(start_date, end_date, category=category)


@make_tool
def sum_event_amounts_tool(
    start_date: str, end_date: str, category: Optional[str] = None
) -> int:
    """Return the *net* amount of valuation-allowance events.

    Args:
        start_date: Inclusive lower-bound date (``YYYY-MM-DD``).
        end_date:   Inclusive upper-bound date (``YYYY-MM-DD``).
        category:   Optional category filter (e.g. ``"INCREASE"``).

    Returns:
        The integer sum of the ``amount`` column over all matching events.
    """
    return sum_event_amounts(start_date, end_date, category=category)


@make_tool
def calculate_percentage_change_tool(start_value: int, end_value: int) -> float:
    """Compute percentage change from *start_value* to *end_value*.

    Args:
        start_value: The initial numeric value (denominator in the % change).
        end_value:   The final numeric value (numerator in the % change).

    Returns:
        A floating-point percentage (negative when ``end_value`` < ``start_value``).
    """
    return calculate_percentage_change(start_value, end_value)


@make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a raw percentage into a human-readable string.

    Args:
        value:     The numeric percentage to be formatted (e.g. ``-23.765``).
        decimals:  Number of digits to keep after the decimal point.  Defaults
                    to ``1``.

    Returns:
        A string such as ``"-23.8%"``.
    """
    return format_percentage(value, decimals=decimals)


# ─────────────────────────────────────────────────────────────────────────────
# Distraction / supplementary tools (not required by the optimal solution)
# ─────────────────────────────────────────────────────────────────────────────


@make_tool
def get_pension_asset_value_tool(date: str, asset_class: str) -> float:
    """Return pension-asset market value for a given *date* and *asset_class*.

    Args:
        date:        Snapshot date in ``YYYY-MM-DD`` format.
        asset_class: Asset-class label (e.g. ``"Equity"`` or ``"Cash"``).

    Returns:
        Market value expressed as a floating-point number.
    """
    return get_pension_asset_value(date, asset_class)


@make_tool
def get_market_index_close_tool(date: str, index_name: str) -> float:
    """Return the closing level of a market index (distractor).

    Args:
        date:       Date in ``YYYY-MM-DD`` format.
        index_name: Index identifier (e.g. ``"S&P 500"``).

    Returns:
        Closing price as a floating-point number.
    """
    return get_market_index_close(date, index_name)


###############################################################################
#                           Agent construction helper                         #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up with every defined tool."""

    tool_registry: List[Tool] = [
        get_opening_balance_tool,
        list_valuation_events_tool,
        sum_event_amounts_tool,
        calculate_percentage_change_tool,
        format_percentage_tool,
        get_pension_asset_value_tool,  # distractor
        get_market_index_close_tool,   # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,          # generous step budget
        verbosity_level=20,    # include intermediate reasoning in verbose log
        return_full_result=True,
    )


###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:  # noqa: D401 – imperative CLI entry-point
    """Parse CLI args, run the agent and persist its answer plus trace."""

    parser = argparse.ArgumentParser(description="Execute the valuation-allowance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or env var OPENAI_API_KEY)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    execution_result = agent.run(system_prompt)

    final_answer: str = execution_result.output.strip()

    trace_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in execution_result.messages
        ],
    }

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()