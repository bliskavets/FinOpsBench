import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific core functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_names,
    get_company_ticker,
    get_company_sector,
    get_fiscal_year_end_date,
    get_total_return_series_id,
    get_series_value_on,
    compute_percentage_return,
    get_latest_total_return_value,
)

###############################################################################
# Helper wrappers that expose plain-Python functions as *tools* for smolagents #
###############################################################################


@_make_tool
def list_all_company_names_tool() -> List[str]:
    """Return an alphabetically sorted list with the names of all companies.

    Returns:
        List[str]: Company names ordered A→Z.
    """
    return list_all_company_names()


@_make_tool
def get_company_ticker_tool(company_name: str) -> str:
    """Resolve a human-readable company name to its stock-ticker symbol.

    Args:
        company_name (str): Exact company name, e.g. "Global Payments Inc.".

    Returns:
        str: Stock ticker symbol such as "GPN".
    """
    return get_company_ticker(company_name)


@_make_tool
def get_company_sector_tool(ticker: str) -> str:
    """Return the economic sector associated with a ticker (distractor tool).

    Args:
        ticker (str): Equity ticker symbol (e.g., "GPN").

    Returns:
        str: Sector name, e.g. "Information Technology".
    """
    return get_company_sector(ticker)


@_make_tool
def get_fiscal_year_end_date_tool(year: int) -> str:
    """Return the ISO-8601 date string representing May 31 of *year*.

    Args:
        year (int): Calendar year, e.g. 2002.

    Returns:
        str: Date in the form "YYYY-05-31".
    """
    return get_fiscal_year_end_date(year)


@_make_tool
def get_total_return_series_id_tool(ticker_or_index_symbol: str) -> int:
    """Fetch the internal identifier for a total-return time-series.

    Args:
        ticker_or_index_symbol (str): Equity ticker ("GPN") or index symbol ("SPX").

    Returns:
        int: Primary-key of the series in the database.
    """
    return get_total_return_series_id(ticker_or_index_symbol)


@_make_tool
def get_series_value_on_tool(series_id: int, date: str) -> float:
    """Retrieve an indexed value for a series on an exact date.

    Args:
        series_id (int): Identifier returned by ``get_total_return_series_id``.
        date (str): ISO date string (YYYY-MM-DD).

    Returns:
        float: Indexed level for that observation.
    """
    return get_series_value_on(series_id, date)


@_make_tool
def compute_percentage_return_tool(start_value: float, end_value: float) -> str:
    """Compute (end − start) / start as a formatted percentage string.

    Args:
        start_value (float): Beginning value.
        end_value (float): Ending value.

    Returns:
        str: Percentage with one decimal and trailing "%", e.g. "-5.8%".
    """
    return compute_percentage_return(start_value, end_value)


@_make_tool
def get_latest_total_return_value_tool(ticker: str) -> float:
    """Return the most recent total-return index level for a ticker (decoy).

    Args:
        ticker (str): Equity ticker, e.g. "GPN".

    Returns:
        float: Latest available index value.
    """
    return get_latest_total_return_value(ticker)


# Register all tools with the agent
_TOOL_OBJECTS = [
    list_all_company_names_tool,
    get_company_ticker_tool,
    get_company_sector_tool,
    get_fiscal_year_end_date_tool,
    get_total_return_series_id_tool,
    get_series_value_on_tool,
    compute_percentage_return_tool,
    get_latest_total_return_value_tool,
]


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ``ToolCallingAgent`` wired to our financial tools.

    Args:
        model_name (str): OpenAI-compatible chat model identifier.
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Optional override for the API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="Destination file for the agent's FINAL answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to capture the agent's reasoning chain & tool invocations",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI compatible chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Construct agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    verbose_payload = {
        "output": final_answer,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages
        ],
    }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
