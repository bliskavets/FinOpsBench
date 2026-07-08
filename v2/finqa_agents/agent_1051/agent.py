import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_ticker_by_company_name,
    get_last_trading_day_of_year,
    get_price_on,
    get_year_end_price,
    calculate_roi,
    list_companies_in_sector,
    get_total_dividends,
)

# ---------------------------------------------------------------------------
# smolagents (optional at runtime – only needed for real LLM execution)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – allow offline execution
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Wrap EACH callable with @tool so the LLM can invoke them.  smolagents is
# strict about docstrings – every argument must be documented!  We therefore
# provide explicit Google-style docstrings that satisfy the parser.
# ---------------------------------------------------------------------------
if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def lookup_ticker_by_company_name_tool(company_name: str) -> str:
        """Resolve the ticker symbol for a company.

        Args:
            company_name: Full legal name of the company (case-sensitive match).

        Returns:
            The primary trading ticker (e.g., "UPS").
        """
        return lookup_ticker_by_company_name(company_name)

    @_make_tool
    def get_last_trading_day_of_year_tool(year: int) -> str:
        """Return the last trading day in a given calendar year.

        Args:
            year: Four-digit year (e.g., 2006).

        Returns:
            ISO-formatted date string of the final recorded trading day.
        """
        return get_last_trading_day_of_year(year)

    @_make_tool
    def get_price_on_tool(date: str, ticker: str) -> float:
        """Return the closing price for a ticker on a specific date.

        Args:
            date: ISO date string (YYYY-MM-DD).
            ticker: Trading ticker symbol.

        Returns:
            Closing price expressed in the same currency as stored (USD).
        """
        return get_price_on(date, ticker)

    @_make_tool
    def get_year_end_price_tool(ticker: str, year: int) -> float:
        """Return the price on the last trading day of the specified year.

        Args:
            ticker: Trading ticker symbol.
            year: Four-digit year.

        Returns:
            Closing price on the last trading day of *year*.
        """
        return get_year_end_price(ticker, year)

    @_make_tool
    def calculate_roi_tool(purchase_price: float, sale_price: float, decimals: int = 1) -> str:
        """Compute the percent return on investment.

        Args:
            purchase_price: Price paid when entering the position.
            sale_price: Price received when exiting the position.
            decimals: Number of decimal places to include in the result.

        Returns:
            ROI formatted as a percentage string (e.g., "-8.9%").
        """
        return calculate_roi(purchase_price, sale_price, decimals)

    @_make_tool
    def list_companies_in_sector_tool(sector_name: str) -> List[str]:
        """List the tickers that belong to a given sector (distractor).

        Args:
            sector_name: Name of the sector (e.g., "Industrials").

        Returns:
            List of ticker symbols in that sector.
        """
        return list_companies_in_sector(sector_name)

    @_make_tool
    def get_total_dividends_tool(ticker: str, start_year: int, end_year: int) -> float:
        """Return cumulative dividends paid during a period (distractor).

        Args:
            ticker: Trading ticker symbol.
            start_year: First fiscal year in the range.
            end_year: Last fiscal year in the range (inclusive).

        Returns:
            Total dividends in USD.
        """
        return get_total_dividends(ticker, start_year, end_year)

    _EXPOSED_TOOLS = [
        lookup_ticker_by_company_name_tool,
        get_last_trading_day_of_year_tool,
        get_price_on_tool,
        get_year_end_price_tool,
        calculate_roi_tool,
        list_companies_in_sector_tool,
        get_total_dividends_tool,
    ]
else:
    _EXPOSED_TOOLS = []  # type: ignore

# ---------------------------------------------------------------------------
# Deterministic “oracle” path – no LLM, used for offline evaluation.
# ---------------------------------------------------------------------------

def _run_oracle() -> str:
    """Compute the answer directly using the reference logic."""
    company_name = "United Parcel Service Inc."
    purchase_year = 2004
    sale_year = 2006

    ticker = lookup_ticker_by_company_name(company_name)
    purchase_price = get_year_end_price(ticker, purchase_year)
    sale_price = get_year_end_price(ticker, sale_year)
    return calculate_roi(purchase_price, sale_price)

# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent (only if smolagents is available).
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":  # type: ignore
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents is not installed – cannot build LLM agent.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=_EXPOSED_TOOLS,
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# Main CLI
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run either the deterministic oracle or an LLM-powered agent."""

    parser = argparse.ArgumentParser(description="Synthetic-finance agent runner")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="oracle")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # Read the system prompt (still passed through to the LLM even though we
    # do not parse it ourselves).
    system_prompt = Path(args.system_prompt_file).read_text()

    if args.model_name.lower() == "oracle":
        answer = _run_oracle()
        verbose_payload = {
            "mode": "oracle",
            "answer": answer,
            "reasoning": "Computed via built-in deterministic logic – no LLM",
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)  # type: ignore[attr-defined]
        answer = result.output.strip()
        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "messages": str(result.messages),
        }

    # Persist outputs ------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    sys.exit(main())