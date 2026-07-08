import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (present in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel      # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in order to run the agent."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementation functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_tickers as _list_all_tickers,
    get_stock_full_name as _get_stock_full_name,
    list_years_available as _list_years_available,
    get_yearly_total_return_factor as _get_yearly_total_return_factor,
    get_yearly_total_return_factors as _get_yearly_total_return_factors,
    multiply_factors as _multiply_factors,
    sample_daily_prices as _sample_daily_prices,
    average_daily_price as _average_daily_price,
)

###############################################################################
# Wrapper helpers – we wrap each low-level function with a small adapter that  #
# sports a *fully-specified* docstring.  smolagents parses these docstrings    #
# to build JSON schemas for the function-calling interface.                    #
###############################################################################

@_make_tool
def list_all_tickers_tool() -> List[str]:
    """Return every ticker symbol contained in the synthetic database.

    Returns:
        A list of ticker symbols (e.g., ["AAPL", "DISCB", "SP500"]).
    """
    return _list_all_tickers()


@_make_tool
def get_stock_full_name_tool(ticker: str) -> str:
    """Return the descriptive name associated with a ticker symbol.

    Args:
        ticker: The security or index ticker symbol (case-insensitive),
            such as ``"DISCB"`` or ``"SP500"``.

    Returns:
        The full human-readable name for the given ticker.
    """
    return _get_stock_full_name(ticker)


@_make_tool
def list_years_available_tool(ticker: str) -> List[int]:
    """List calendar years for which *yearly* total-return factors exist.

    Args:
        ticker: Ticker symbol whose yearly data availability should be queried.

    Returns:
        A list of 4-digit years sorted in ascending order.
    """
    return _list_years_available(ticker)


@_make_tool
def get_yearly_total_return_factor_tool(ticker: str, year: int) -> float:
    """Fetch the total-return factor (1 + r) for *one* ticker in *one* year.

    Args:
        ticker: Ticker symbol of the security / index.
        year:   Four-digit calendar year (e.g., 2016).

    Returns:
        The total-return factor for the specified (ticker, year) pair.
    """
    return _get_yearly_total_return_factor(ticker, year)


@_make_tool
def get_yearly_total_return_factors_tool(ticker: str, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping of yearly total-return factors for an inclusive range.

    Args:
        ticker:      Ticker symbol of the security / index.
        start_year:  First year in the range (inclusive).
        end_year:    Last year in the range (inclusive).

    Returns:
        A dictionary where each key is a year and the value is the corresponding
        total-return factor.
    """
    return _get_yearly_total_return_factors(ticker, start_year, end_year)


@_make_tool
def multiply_factors_tool(factors: List[float]) -> float:
    """Multiply a sequence of numeric factors and return their product.

    Args:
        factors: A list of numeric factors (e.g., [0.9, 1.1, 1.05]).

    Returns:
        The cumulative product of the supplied factors.
    """
    return _multiply_factors(factors)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal solution  #
# ---------------------------------------------------------------------------

@_make_tool
def sample_daily_prices_tool(ticker: str, year: int, n: int = 5) -> List[float]:
    """Return up to *n* randomly selected adjusted-close prices for a year.

    Args:
        ticker: Ticker symbol to query.
        year:   Four-digit calendar year.
        n:      Maximum number of prices to return (default 5).

    Returns:
        A list of adjusted-close prices (floats).
    """
    return _sample_daily_prices(ticker, year, n)


@_make_tool
def average_daily_price_tool(ticker: str, year: int) -> float:
    """Compute the mean adjusted-close price for *ticker* during *year*.

    Args:
        ticker: Ticker symbol.
        year:   Four-digit calendar year.

    Returns:
        The average adjusted-close price for that year.
    """
    return _average_daily_price(ticker, year)

###############################################################################
# Assemble the list of Tool objects                                           #
###############################################################################

TOOLS: List[Tool] = [
    list_all_tickers_tool,
    get_stock_full_name_tool,
    list_years_available_tool,
    get_yearly_total_return_factor_tool,
    get_yearly_total_return_factors_tool,
    multiply_factors_tool,
    # Distraction helpers
    sample_daily_prices_tool,
    average_daily_price_tool,
]

###############################################################################
# Helper – construct the ToolCallingAgent                                     #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Name / ID of the chat model to use (defaults to OpenAI's
            ``gpt-3.5-turbo-0613``).
        api_key:    API key for the LLM backend (if required).
        api_base:   Optional custom base URL for self-hosted / proxy endpoints.

    Returns:
        An initialised ``ToolCallingAgent`` ready to be run with a system prompt.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,          # generous budget; optimal plan takes ~4 calls
        verbosity_level=20,    # include detailed reasoning in verbose output
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and save both its short and verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the LLM provider")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build and run the agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # ``run_result.output`` already holds the final LLM answer (string)
    Path(args.output).write_text(run_result.output.strip())

    # Persist verbose artefact (messages + tool calls) for debugging
    verbose_payload: Dict[str, Any] = {
        "output": run_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)
            for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()