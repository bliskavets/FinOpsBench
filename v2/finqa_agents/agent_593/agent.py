import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval harness must provide smolagents
    raise ImportError(
        "The 'smolagents' package is required.  Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    company_overview,
    list_exchanges_for_date,
    get_closing_price,
    get_holders_count,
    compute_market_value,
    average_monthly_price,
    list_all_symbols,
)

###############################################################################
# Wrapper functions – exposed to the LLM as callable *tools*.
###############################################################################


@_make_tool
def company_overview_tool(symbol: str) -> dict:  # noqa: D401
    """Return basic metadata for a given stock symbol.

    Args:
        symbol: Ticker symbol of the company (e.g., "MKTX").

    Returns:
        A dictionary containing at least the keys ``id``, ``symbol`` and ``name``.
    """
    return company_overview(symbol)


@_make_tool
def list_exchanges_for_date_tool(symbol: str, date: str) -> List[str]:  # noqa: D401
    """List all exchanges that recorded a closing price for the stock on a date.

    Args:
        symbol: Ticker symbol (e.g., "MKTX").
        date: Calendar date in ``YYYY-MM-DD`` format (e.g., "2015-02-20").

    Returns:
        A list of exchange names (strings) that have a price record for the stock
        on the specified date.
    """
    return list_exchanges_for_date(symbol, date)


@_make_tool
def get_closing_price_tool(symbol: str, exchange_name: str, date: str) -> float:  # noqa: D401
    """Fetch the closing price for a stock on a given exchange and date.

    Args:
        symbol: Stock ticker (e.g., "MKTX").
        exchange_name: Human-readable exchange name (e.g., "NASDAQ Global Select Market").
        date: Trading date in ``YYYY-MM-DD`` format.

    Returns:
        The closing price as a floating-point number.
    """
    return get_closing_price(symbol, exchange_name, date)


@_make_tool
def get_holders_count_tool(symbol: str, category_description: str, date: str) -> int:  # noqa: D401
    """Return number of holders for *symbol* in a holder category on a date.

    Args:
        symbol: Stock ticker (e.g., "MKTX").
        category_description: Holder category description, typically "record" or "beneficial".
        date: Calendar date in ``YYYY-MM-DD`` format.

    Returns:
        Integer count of holders.
    """
    return get_holders_count(symbol, category_description, date)


@_make_tool
def compute_market_value_tool(price: float, holders: int) -> str:  # noqa: D401
    """Compute and format *price × holders*.

    Args:
        price: Share price (float).
        holders: Number of holders (int).

    Returns:
        Formatted string with a leading dollar sign and two decimals, e.g. ``"$ 1234.56"``.
    """
    return compute_market_value(price, holders)


# -------------------------  supplementary / distractor  ---------------------


@_make_tool
def average_monthly_price_tool(symbol: str, year: int, month: int, exchange_name: Optional[str] = None) -> float:
    """Average closing price for a stock during a specific month.

    Args:
        symbol: Stock ticker symbol.
        year: Four-digit year (e.g., 2015).
        month: Month number (1–12).
        exchange_name: Optional exchange filter; if provided, only prices from
            that exchange are averaged.

    Returns:
        Average closing price across the selected period.
    """
    return average_monthly_price(symbol, year, month, exchange_name)


@_make_tool
def list_all_symbols_tool() -> List[str]:
    """Return every ticker symbol present in the database.

    Returns:
        A list of ticker symbols as strings.
    """
    return list_all_symbols()


###############################################################################
# Agent construction helper
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Wire up the LLM model with all declared tools and return the agent instance."""

    tool_objects = [
        company_overview_tool,
        list_exchanges_for_date_tool,
        get_closing_price_tool,
        get_holders_count_tool,
        compute_market_value_tool,
        average_monthly_price_tool,  # decoy
        list_all_symbols_tool,       # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # produce detailed reasoning in verbose output
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################


def main() -> None:  # noqa: D401 – conventional name
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional non-default base URL for the API")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full reasoning / tool trace")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build the agent & run it
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # returns ToolAgentResult from smolagents

    # The actual answer string expected by the grader is in `output` field.
    final_answer: str = result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Store verbose JSON: include messages and tool trace for debugging.
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],  # type: ignore[attr-defined]
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
