import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra provides it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "   pip install smolagents\n" + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-level logic imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_name,
    get_company_sector,
    get_quarterly_dividends,
    calculate_total_dividends,
    calculate_percentage_change,
    format_as_percentage,
    get_stock_split_history,
    get_average_quarterly_dividend,
)

###############################################################################
#                             Tool wrappers                                   #
###############################################################################
# NOTE:  smolagents auto-generates JSON schemas for tool calls from function   #
# signatures AND docstrings.  Therefore every argument **must** be documented  #
# in the docstring under an "Args:" section (Google-style).                   #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return all ticker symbols found in the database.

    Returns:
        List[str]: Alphabetically-sorted list of ticker symbols (e.g. ["BA", "LMT", ...]).
    """
    return list_all_companies()


@_make_tool
def get_company_name_tool(symbol: str) -> str:
    """Look up the full legal company name for a stock-ticker symbol.

    Args:
        symbol (str): Stock-ticker symbol, for example "LMT".

    Returns:
        str: Full company name (e.g. "Lockheed Martin Corporation").
    """
    return get_company_name(symbol)


@_make_tool
def get_company_sector_tool(symbol: str) -> str:
    """Return the sector / industry classification for a ticker symbol.

    Args:
        symbol (str): Stock-ticker symbol to query.

    Returns:
        str: Sector name (e.g. "Aerospace & Defense").
    """
    return get_company_sector(symbol)


@_make_tool
def get_quarterly_dividends_tool(symbol: str, year: int) -> List[float]:
    """Fetch the per-share dividend amounts for each quarter of a year.

    Args:
        symbol (str): Stock-ticker symbol (e.g. "LMT").
        year (int): Fiscal year, such as 2018.

    Returns:
        List[float]: List of dividend figures ordered Q1→Q4.  Missing quarters are omitted.
    """
    return get_quarterly_dividends(symbol, year)


@_make_tool
def calculate_total_dividends_tool(values: List[float]) -> float:
    """Aggregate a list of dividend numbers into a yearly total.

    Args:
        values (List[float]): Numeric quarterly dividend values.

    Returns:
        float: Sum of values rounded internally for precision.
    """
    return calculate_total_dividends(values)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): Updated / more recent figure.
        old_value (float): Baseline / older figure.
        decimals (int, optional): Number of decimal places to round to. Defaults to 1.

    Returns:
        float: Percentage change rounded to *decimals* places.
    """
    return calculate_percentage_change(new_value, old_value, decimals)


@_make_tool
def format_as_percentage_tool(value: float, trailing_symbol: bool = True) -> str:
    """Format a float as a human-readable percentage string.

    Args:
        value (float): Numeric percentage, e.g. 9.9.
        trailing_symbol (bool, optional): If True append "%". Defaults to True.

    Returns:
        str: Formatted percentage string (e.g. "9.9%" or "9.9").
    """
    return format_as_percentage(value, trailing_symbol)

###############################################################################
#                  Distractor / non-essential tool wrappers                   #
###############################################################################


@_make_tool
def get_stock_split_history_tool(symbol: str) -> List[Tuple[str, str]]:
    """Return the stock-split history for a company.

    Args:
        symbol (str): Ticker symbol to look up.

    Returns:
        List[Tuple[str, str]]: List of pairs (split_date, split_ratio) ordered by date.
    """
    return get_stock_split_history(symbol)


@_make_tool
def get_average_quarterly_dividend_tool(symbol: str, year: int) -> float:
    """Compute the average quarterly dividend for a company in a year.

    Args:
        symbol (str): Stock-ticker symbol.
        year (int): Fiscal year.

    Returns:
        float: Average quarterly dividend.
    """
    return get_average_quarterly_dividend(symbol, year)


###############################################################################
#                         Agent construction helper                           #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all available wrapper-tools.

    Args:
        model_name (str): Chat-completion model identifier.
        api_key (Optional[str]): Provider API key, if required.
        api_base (Optional[str]): Alternative base URL for the API endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready for inference.
    """
    toolset = [
        list_all_companies_tool,
        get_company_name_tool,
        get_company_sector_tool,
        get_quarterly_dividends_tool,
        calculate_total_dividends_tool,
        calculate_percentage_change_tool,
        format_as_percentage_tool,
        get_stock_split_history_tool,
        get_average_quarterly_dividend_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,       # safety valve
        verbosity_level=20, # capture intermediate reasoning
        return_full_result=True,
    )


###############################################################################
#                                 CLI                                         #
###############################################################################

def main() -> None:  # noqa: D401 (imperative mood acceptable)
    """Entry-point: run the agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the dividend-analysis agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (e.g., Azure OpenAI)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build and run agent
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist results
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Capture messages / tool calls for debugging (convert to str for JSON)
    verbose_payload = {
        "output": final_answer,
        "messages": [str(msg) for msg in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()