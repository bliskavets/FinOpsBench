import argparse
import json
from pathlib import Path
from typing import List, Optional

try:
    # smolagents must be available in the evaluation environment
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required for `agent.py` but is not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic is implemented in `tools_augmented.py`. We import the
# real business functions here and expose **thin wrappers** that carry rich
# doc-strings so the LLM understands how/when to call them.
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_stock_id_by_symbol,
    fetch_cumulative_value_for_stock_id,
    calculate_percentage_return,
    fetch_stock_series,
    list_all_stock_symbols,
    fetch_market_index_value,
)

###############################################################################
# 🛠️  Tool wrappers – properly documented for smolagents JSON-schema extractor.
###############################################################################


@_make_tool
def get_stock_internal_id(symbol: str) -> int:  # noqa: D401
    """Return the internal numeric ID for a stock ticker.

    Args:
        symbol: Stock ticker such as "DISCB" (case-insensitive).

    Returns:
        The integer ID used internally by the database.
    """
    return fetch_stock_id_by_symbol(symbol)


@_make_tool
def get_stock_cumulative_value(stock_id: int, price_date: str) -> float:  # noqa: D401
    """Return the cumulative TSR value for a stock on a given date.

    Args:
        stock_id: Numeric ID obtained from :pyfunc:`get_stock_internal_id`.
        price_date: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        Cumulative value where *100.00* represents the initial $100 investment.
    """
    return fetch_cumulative_value_for_stock_id(stock_id, price_date)


@_make_tool
def compute_percentage_return(start_value: float, end_value: float) -> float:  # noqa: D401
    """Compute the percentage change between two values.

    Args:
        start_value: Numerical value at the *start* date (must be non-zero).
        end_value: Numerical value at the *end* date.

    Returns:
        Percentage change rounded to two decimals. Positive numbers indicate
        gains; negative numbers indicate losses.
    """
    return calculate_percentage_return(start_value, end_value)

# ---------------------------------------------------------------------------
# Supplementary / decoy tools – not required for the optimal solution but
# exposed to increase the search space for the agent.
# ---------------------------------------------------------------------------


@_make_tool
def get_stock_series(symbol: str) -> Optional[str]:  # noqa: D401
    """Return the share-series descriptor for a given stock symbol.

    Args:
        symbol: Stock ticker (e.g., "DISCB").

    Returns:
        Human-readable series label such as "Series B", or *None* if absent.
    """
    return fetch_stock_series(symbol)


@_make_tool
def list_all_stocks() -> List[str]:  # noqa: D401
    """List every stock ticker stored in the database.

    Returns:
        An alphabetically-sorted list of stock symbols (strings).
    """
    return list_all_stock_symbols()


@_make_tool
def get_market_index_value(index_name: str, price_date: str) -> float:  # noqa: D401
    """Return the cumulative value for a market index on a given date.

    Args:
        index_name: Name of the index (e.g., "S&P 500").
        price_date: ISO date string (YYYY-MM-DD).

    Returns:
        The cumulative value for that index on the specified date.
    """
    return fetch_market_index_value(index_name, price_date)

###############################################################################
# 🧠  Helper to build the agent instance wired to our tool wrappers.
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent with all available tools."""

    tool_registry = [
        get_stock_internal_id,
        get_stock_cumulative_value,
        compute_percentage_return,
        # Noise / exploratory helpers
        get_stock_series,
        list_all_stocks,
        get_market_index_value,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=10,            # generous but bounded
        verbosity_level=20,      # include chain-of-thought in verbose output
        return_full_result=True, # return structured result object
    )
    return agent

###############################################################################
# 🚀  CLI – orchestrates the run and writes outputs required by the grader.
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the tool-augmented LLM agent on the finance scenario.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Create and run the agent ------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist artefacts --------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "output": final_answer,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
                    for m in run_result.messages
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
