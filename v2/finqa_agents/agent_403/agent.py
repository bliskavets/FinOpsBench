import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Ensure the augmented database exists before any queries happen.
# ---------------------------------------------------------------------------
try:
    from synthetic_db_generator_augmented import build_database  # type: ignore

    build_database("synthetic_finance.db")  # idempotent; safe to call every run
except Exception as exc:  # pragma: no cover – defensive
    print(f"[agent.py] Warning: could not build synthetic DB: {exc}")

# ---------------------------------------------------------------------------
# smolagents – LLM + tool framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – eval env should have it
    raise SystemExit(
        "The 'smolagents' package is required but not installed. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions implemented in our environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_benchmarks,
    list_available_currencies,
    list_benchmark_currencies,
    get_price_in_currency,
    convert_currency,
    compute_percentage_change,
    get_latest_price,
)

###############################################################################
# Wrap each function so that the LLM can invoke it.  IMPORTANT: every tool
# *must* have explicit type hints for both arguments *and* the return type –
# smolagents validates this strictly.
###############################################################################


@_make_tool
def list_available_benchmarks_tool() -> List[str]:
    """Return the names of all commodity / energy benchmarks stored in the DB."""

    return list_available_benchmarks()


@_make_tool
def list_available_currencies_tool() -> List[str]:
    """Return ISO currency codes for which price data exist in the DB."""

    return list_available_currencies()


@_make_tool
def list_benchmark_currencies_tool(benchmark_name: str) -> List[str]:
    """List currencies in which *benchmark_name* has price records.

    Args:
        benchmark_name: Benchmark (e.g., "WTI Crude Oil").
    Returns:
        Alphabetically-sorted ISO codes, e.g., ["EUR", "USD"].
    """

    return list_benchmark_currencies(benchmark_name)


@_make_tool
def get_price_in_currency_tool(benchmark_name: str, year: int, currency_code: str) -> float:
    """Return stored price for (benchmark, year, currency).

    Args:
        benchmark_name: Name of the benchmark.
        year: Calendar year (e.g., 2009).
        currency_code: ISO code (e.g., "USD").
    Returns:
        Numeric price as float.
    """

    return get_price_in_currency(benchmark_name, year, currency_code)


@_make_tool
def convert_currency_tool(amount: float, from_currency: str, to_currency: str) -> float:
    """Convert *amount* between currencies using stored FX spot rates.

    Args:
        amount: Numeric amount in *from_currency* units.
        from_currency: ISO of source currency.
        to_currency: ISO of target currency.
    Returns:
        Converted amount in *to_currency* units.
    """

    return convert_currency(amount, from_currency, to_currency)


@_make_tool
def compute_percentage_change_tool(old_price: float, new_price: float, decimals: int = 1) -> float:
    """Compute percent change between two prices.

    Args:
        old_price: Starting value.
        new_price: Ending value.
        decimals: Number of decimals for rounding.
    Returns:
        Percent change rounded to *decimals* places.
    """

    return compute_percentage_change(old_price, new_price, decimals)


@_make_tool
def get_latest_price_tool(benchmark_name: str, currency_code: str = "USD") -> float:
    """Return the most recent yearly price for *benchmark_name*.

    Args:
        benchmark_name: Name of benchmark.
        currency_code: ISO currency code (default "USD").
    Returns:
        Latest price as float.
    """

    return get_latest_price(benchmark_name, currency_code)


# All tool objects exposed to the LLM
TOOLS = [
    list_available_benchmarks_tool,
    list_available_currencies_tool,
    list_benchmark_currencies_tool,
    get_price_in_currency_tool,
    convert_currency_tool,
    compute_percentage_change_tool,
    get_latest_price_tool,
]

# ---------------------------------------------------------------------------
# Helper to instantiate the agent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to our custom tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=1,  # quieter; full trace still captured
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will contain the agent's reasoning & tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
