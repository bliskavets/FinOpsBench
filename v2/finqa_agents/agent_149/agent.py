import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the evaluation environment provides smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific pure-python helpers coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_investment_names,
    get_ticker_for_investment,
    get_price_for_ticker_on_date,
    calculate_percentage_return,
    get_investments_by_category,
    search_investments,
    get_average_dividend,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @tool so that the LLM can invoke it.
# NOTE: smolagents needs properly documented *Args* / *Returns* sections.
# ---------------------------------------------------------------------------

@make_tool
def list_all_investment_names_tool() -> List[str]:
    """Return every investment name stored in the augmented database.

    Returns:
        A list of investment names sorted alphabetically.
    """
    return list_all_investment_names()


@make_tool
def get_ticker_for_investment_tool(investment_name: str) -> str:
    """Return the ticker symbol for a given investment.

    Args:
        investment_name: The exact *official* name of the investment as stored
            in the database (e.g. "Humana Inc.").

    Returns:
        The ticker symbol corresponding to *investment_name* (e.g. "HUM").
    """
    return get_ticker_for_investment(investment_name)


@make_tool
def get_price_for_ticker_on_date_tool(ticker: str, date: str) -> float:
    """Return the recorded closing price for *ticker* on *date*.

    Args:
        ticker: Ticker symbol such as "HUM".
        date:  The calendar date in ISO format ``YYYY-MM-DD``.

    Returns:
        The closing price as a float. Raises ``ValueError`` if unavailable.
    """
    return get_price_for_ticker_on_date(ticker, date)


@make_tool
def calculate_percentage_return_tool(start_price: float, end_price: float) -> float:
    """Calculate the percentage change between two prices.

    Args:
        start_price: Price at the beginning of the interval.
        end_price:   Price at the end of the interval.

    Returns:
        The arithmetic percentage change, e.g. 62.0 means 62 %.
    """
    return calculate_percentage_return(start_price, end_price)


# ---------------------------------------------------------------------------
# Supplementary (non-essential) tools – included to add some distraction
# ---------------------------------------------------------------------------

@make_tool
def get_investments_by_category_tool(category: str) -> List[str]:
    """List investments that belong to *category* (case-insensitive).

    Args:
        category: Category string, e.g. "Healthcare Provider".

    Returns:
        A list of matching investment names.
    """
    return get_investments_by_category(category)


@make_tool
def search_investments_tool(keyword: str) -> List[str]:
    """Fuzzy-search investments whose name or ticker contains *keyword*.

    Args:
        keyword: Sub-string to match (case-insensitive).

    Returns:
        List of matching investment names.
    """
    return search_investments(keyword)


@make_tool
def get_average_dividend_tool(investment_name: str, start_date: str, end_date: str) -> float:
    """Return the average cash dividend between two dates.

    Args:
        investment_name: Official investment name as in the database.
        start_date:      Start of the window ``YYYY-MM-DD``.
        end_date:        End of the window ``YYYY-MM-DD``.

    Returns:
        Average dividend amount (float). Raises if data is missing.
    """
    return get_average_dividend(investment_name, start_date, end_date)


# ---------------------------------------------------------------------------
# Helper to construct a ready-to-use ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to every tool."""

    tool_objects: List[Tool] = [
        list_all_investment_names_tool,
        get_ticker_for_investment_tool,
        get_price_for_ticker_on_date_tool,
        calculate_percentage_return_tool,
        # Supplementary tools
        get_investments_by_category_tool,
        search_investments_tool,
        get_average_dividend_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance-return QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣ Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣ Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣ Persist the concise answer and full reasoning trace
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
