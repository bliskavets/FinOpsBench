import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency (provided by the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but missing. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_index_id_by_name,
    get_index_value_by_id,
    calculate_return_percentage,
    calculate_profit_from_investment,
    round_to_nearest_ten_thousand,
    list_market_indexes_in_region,
    get_full_time_series,
    sample_random_trades,
)

# ---------------------------------------------------------------------------
# Thin wrappers so the LLM can call Python functions via the tool protocol
# Each wrapper **must** have complete docstrings (Args / Returns) so that
# smolagents can derive a JSON schema – otherwise a runtime error is raised.
# ---------------------------------------------------------------------------


@make_tool
def find_index_id_by_name_tool(index_name: str) -> int:
    """Return the internal numeric identifier for a market index.

    Args:
        index_name: Exact name of the market index (e.g. "NASDAQ Composite").

    Returns:
        The unique integer ID of the requested market index in the database.
    """
    return find_index_id_by_name(index_name)


@make_tool
def get_index_value_by_id_tool(index_id: int, date: str) -> float:
    """Fetch the indexed level (base 100 on 2009-01-03) for a given index/date.

    Args:
        index_id: Identifier obtained via ``find_index_id_by_name_tool``.
        date: ISO-formatted date string (``YYYY-MM-DD``).

    Returns:
        The index level (float) registered for *date*.
    """
    return get_index_value_by_id(index_id, date)


@make_tool
def calculate_return_percentage_tool(initial_value: float, final_value: float) -> float:
    """Compute the cumulative return between two index levels.

    Args:
        initial_value: Index level at the start date.
        final_value: Index level at the end date.

    Returns:
        Return expressed as a decimal fraction (e.g. ``0.25`` for +25 %).
    """
    return calculate_return_percentage(initial_value, final_value)


@make_tool
def calculate_profit_from_investment_tool(principal: float, return_percentage: float) -> float:
    """Convert a return percentage into dollar profit.

    Args:
        principal: Amount initially invested (USD).
        return_percentage: Return as decimal fraction (e.g. ``0.3932``).

    Returns:
        Profit/loss (USD) for the supplied principal.
    """
    return calculate_profit_from_investment(principal, return_percentage)


@make_tool
def round_to_nearest_ten_thousand_tool(amount: float) -> int:
    """Round a dollar *amount* to the nearest 10 000.

    Args:
        amount: Dollar figure to round.

    Returns:
        The rounded value as an *integer*.
    """
    return round_to_nearest_ten_thousand(amount)

# ---------------------------- Distractor / exploration tools ---------------


@make_tool
def list_market_indexes_in_region_tool(region: str) -> List[str]:
    """List all market indexes located in the specified geographic *region*.

    Args:
        region: Region string stored in the database (e.g. ``"US"``).

    Returns:
        A list of index names (strings) belonging to *region*.
    """
    return list_market_indexes_in_region(region)


@make_tool
def get_full_time_series_tool(index_name: str) -> Dict[str, float]:
    """Retrieve the complete date/level mapping for *index_name*.

    Args:
        index_name: Exact name of the market index.

    Returns:
        A dict mapping ``YYYY-MM-DD`` dates to index values (float).
    """
    return get_full_time_series(index_name)


@make_tool
def sample_random_trades_tool(index_name: str, n: int = 3) -> List[dict]:
    """Return *n* random synthetic trade ledger rows for *index_name*.

    This helper is **irrelevant** to solving the task – it exists only to add
    depth and possible distractions to the toolset.

    Args:
        index_name: Market index whose fake trades should be sampled.
        n: Number of random rows to return (default = 3).

    Returns:
        A list of dicts, each with keys ``trade_date``, ``quantity`` and
        ``price``.
    """
    return sample_random_trades(index_name, n)

# ---------------------------------------------------------------------------
# Build the agent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to all declared tools.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the LLM provider (if required).
        api_base: Custom endpoint base URL (optional).

    Returns:
        A configured ``ToolCallingAgent`` ready for execution.
    """
    tools = [
        # Core tools
        find_index_id_by_name_tool,
        get_index_value_by_id_tool,
        calculate_return_percentage_tool,
        calculate_profit_from_investment_tool,
        round_to_nearest_ten_thousand_tool,
        # Extras / distractors
        list_market_indexes_in_region_tool,
        get_full_time_series_tool,
        sample_random_trades_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=10,  # increase for richer reasoning logs
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# Command-line entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="Destination file for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full reasoning / tool logs")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # Extract answer string (agent ensures it is plain text / int in str form)
    answer_str: str = str(getattr(result, "output", result)).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_str)

    # Prepare a JSON-serialisable verbose payload
    messages_serialisable = []
    for m in getattr(result, "messages", []):
        try:
            json.dumps(m)
            messages_serialisable.append(m)
        except (TypeError, ValueError):
            messages_serialisable.append(str(m))

    verbose_payload = {
        "final_answer": answer_str,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()