import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# third-party: smolagents (present in the evaluation container)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via pip:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
#  Domain-specific primitives imported from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_benchmarks,
    get_index_metadata,
    list_available_dates,
    get_index_value_on_date,
    get_first_and_last_values_between,
    calculate_percentage_change,
    get_daily_closing_price,
    list_tickers_with_price_data,
)

# =============================================================================
#  Wrap each function with the @tool decorator so that the LLM can call it
#  The docstrings MUST describe *every* argument, otherwise smolagents cannot
#  derive a JSON schema – this was the root-cause of the earlier failure.
# =============================================================================


@_make_tool
def list_all_benchmarks_tool() -> List[str]:
    """Return the names of every benchmark / index stored in the database."""

    return list_all_benchmarks()


@_make_tool
def get_index_metadata_tool(index_name: str) -> Dict[str, Optional[str]]:  # type: ignore[type-arg]
    """Retrieve meta-data (category, region …) for a given benchmark.

    Args:
        index_name: Name of the benchmark / index (case-insensitive).

    Returns:
        Dictionary with keys such as ``category`` and ``region``.
    """

    return get_index_metadata(index_name)


@_make_tool
def list_available_dates_tool(index_name: str) -> List[str]:
    """List all dates for which cumulative-return data exists for the benchmark.

    Args:
        index_name: Name of the benchmark / index (case-insensitive).

    Returns:
        A sorted list of ISO date strings (``YYYY-MM-DD``).
    """

    return list_available_dates(index_name)


@_make_tool
def get_index_value_on_date_tool(index_name: str, date: str) -> float:
    """Return the cumulative value (basis = $100) for *index_name* on *date*.

    Args:
        index_name: Benchmark / index name.
        date: Observation date (either ``YYYY-MM-DD`` or ``M/D/YYYY``).

    Returns:
        Cumulative value (e.g., ``127.0``) representing what $100 invested at
        inception would be worth on the specified date.
    """

    return get_index_value_on_date(index_name, date)


@_make_tool
def get_first_and_last_values_between_tool(index_name: str, start_date: str, end_date: str) -> Tuple[float, float]:
    """Fetch the earliest value ≥ *start_date* and the latest value ≤ *end_date*.

    Args:
        index_name: Benchmark / index name.
        start_date: Interval start (inclusive) – ``YYYY-MM-DD`` or ``M/D/YYYY``.
        end_date:   Interval end   (inclusive).

    Returns:
        Tuple ``(first_value, last_value)``.
    """

    return get_first_and_last_values_between(index_name, start_date, end_date)


@_make_tool
def calculate_percentage_change_tool(initial_value: float, final_value: float) -> float:
    """Compute the percentage change between two values.

    Args:
        initial_value: Value at the beginning of the period.
        final_value:   Value at the end of the period.

    Returns:
        Percentage change computed as ``(final − initial) / initial × 100``.
    """

    return calculate_percentage_change(initial_value, final_value)


# ---------------------------------------------------------------------------
#  Decoy / noise tools – exposed to the agent but not needed for the answer
# ---------------------------------------------------------------------------


@_make_tool
def get_daily_closing_price_tool(ticker: str, date: str) -> float:
    """Return the (decoy) daily closing price for an equity ticker.

    Args:
        ticker: Stock ticker symbol (e.g., ``AAPL``).
        date:   Trading date (``YYYY-MM-DD`` or ``M/D/YYYY``).
    """

    return get_daily_closing_price(ticker, date)


@_make_tool
def list_tickers_with_price_data_tool() -> List[str]:
    """List equity tickers for which dummy daily-price data exists."""

    return list_tickers_with_price_data()


# =============================================================================
#  Helper – create a ToolCallingAgent wired up to the above wrappers
# =============================================================================

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_all_benchmarks_tool,
        get_index_metadata_tool,
        list_available_dates_tool,
        get_index_value_on_date_tool,
        get_first_and_last_values_between_tool,
        calculate_percentage_change_tool,
        get_daily_closing_price_tool,   # decoy
        list_tickers_with_price_data_tool,  # decoy
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,          # more than enough for this task
        verbosity_level=20,    # include tool call traces in verbose output
        return_full_result=True,
    )


# =============================================================================
#  CLI entry-point – conforms to the evaluation harness signature
# =============================================================================

def main():  # noqa: D401 – simple procedural CLI
    parser = argparse.ArgumentParser(description="Run the QA agent with tool-calling capability.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var can also be used)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL if using a proxy / self-hosted model")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "final_answer": agent_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
