import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the package is guaranteed to exist at evaluation time
    raise ImportError(
        "The `smolagents` package is required but not installed in the runtime environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_tickers,
    get_company_id_by_ticker,
    get_quarter_id,
    get_price_stat,
    get_trading_day_id,
    get_trading_day_price,
    quarter_name_to_number,
    percentage_change,
    get_random_daily_close,
)

###############################################################################
#  Wrapper section – every helper function is exposed as a *tool*.
#  Docstrings MUST use **Google-style** "Args:" / "Returns:" sections so that
#  `smolagents` can parse them into JSON schemas without raising exceptions.
###############################################################################


@_tool
def list_company_tickers_tool() -> List[str]:
    """Return all ticker symbols present in the synthetic database.

    Returns:
        List[str]: A sorted list of ticker symbols (e.g. ["BAR", "BAZ", "REG"]).
    """
    return list_company_tickers()


@_tool
def get_company_id_by_ticker_tool(ticker: str) -> int:
    """Convert *ticker* into the internal company identifier.

    Args:
        ticker (str): The company ticker symbol (case-insensitive), e.g. "REG".

    Returns:
        int: The primary-key that identifies the company in the DB.
    """
    return get_company_id_by_ticker(ticker)


@_tool
def get_quarter_id_tool(company_id: int, fiscal_year: int, quarter_no: int) -> int:
    """Retrieve the *quarter* table id for the specified parameters.

    Args:
        company_id (int): Internal company id obtained via ``get_company_id_by_ticker_tool``.
        fiscal_year (int): Four-digit fiscal year, e.g. 2004.
        quarter_no (int): Quarter number (1-4).

    Returns:
        int: Row id of the matching quarter.
    """
    return get_quarter_id(company_id, fiscal_year, quarter_no)


@_tool
def get_price_stat_tool(quarter_id: int, stat_type: str) -> float:
    """Fetch a price statistic ("high", "low", etc.) for a given quarter.

    Args:
        quarter_id (int): Row id from the *quarter* table.
        stat_type (str): Statistic type – typically "high" or "low".

    Returns:
        float: The requested price value.
    """
    return get_price_stat(quarter_id, stat_type)


@_tool
def get_trading_day_id_tool(company_id: int, trade_date: str) -> int:
    """Return *trading_day* row id for *company_id* on *trade_date*.

    Args:
        company_id (int): Internal company identifier.
        trade_date (str): ISO-8601 date (YYYY-MM-DD).

    Returns:
        int: Row id of the trading day.
    """
    return get_trading_day_id(company_id, trade_date)


@_tool
def get_trading_day_price_tool(trading_day_id: int, price_type: str) -> float:
    """Retrieve a price for the specified trading day.

    Args:
        trading_day_id (int): Row id obtained from ``get_trading_day_id_tool``.
        price_type (str): Which price to fetch – "open", "close", "high", or "low".

    Returns:
        float: The price value.
    """
    return get_trading_day_price(trading_day_id, price_type)


@_tool
def quarter_name_to_number_tool(name: str) -> int:
    """Convert common quarter names to their numeric representation.

    Args:
        name (str): A human-readable quarter label, e.g. "Q4" or "quarter ended June 30".

    Returns:
        int: Quarter number between 1 and 4.
    """
    return quarter_name_to_number(name)


@_tool
def percentage_change_tool(start_price: float, end_price: float) -> float:
    """Compute percentage change from *start_price* to *end_price*.

    Args:
        start_price (float): The initial price.
        end_price (float): The final price.

    Returns:
        float: Percentage change rounded to one decimal place.
    """
    return percentage_change(start_price, end_price)


# A distractor tool – not necessary for the optimal reasoning path
@_tool
def get_random_daily_close_tool(company_ticker: str) -> float:
    """Return a random 2005 closing price for *company_ticker*.

    Args:
        company_ticker (str): Ticker symbol for which the random price is desired.

    Returns:
        float: A randomly selected closing price from 2005.
    """
    return get_random_daily_close(company_ticker)


# ---------------------------------------------------------------------------
# Helper that assembles the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to every finance-domain tool.

    Args:
        model_name (str): The chat model id (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tool_objs = [
        list_company_tickers_tool,
        get_company_id_by_ticker_tool,
        get_quarter_id_tool,
        get_price_stat_tool,
        get_trading_day_id_tool,
        get_trading_day_price_tool,
        quarter_name_to_number_tool,
        percentage_change_tool,
        get_random_daily_close_tool,  # distractor
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=12,       # enough for the task; avoids infinite loops
        verbosity_level=20, # include tool-call traces in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative
    """Execute the LLM-powered agent and save its outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's short answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with detailed reasoning / tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolAgentResult

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # The *messages* object is not JSON-serialisable by default, so we convert
    # each entry to its string representation.  This is sufficient for later
    # debugging / inspection.
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
