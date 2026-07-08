import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# smolagents imports (LLM + tool calling framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluator will provide package
    raise ImportError(
        "The 'smolagents' package is required to run this script.\n"
        "Install it via:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_tickers,
    get_company_overview,
    get_company_id,
    get_outstanding_shares,
    get_registered_holders,
    calculate_average_shares_per_holder,
    get_closing_price_on_date,  # distraction tool; still exposed
)

###############################################################################
# 🛠️  Wrap each raw Python function into a smolagents Tool                    #
###############################################################################


@make_tool
def list_all_tickers_tool() -> List[str]:
    """Return every ticker symbol stored in the finance database.

    Returns:
        A list of ticker strings, e.g. ["AAPL", "MSFT", "REG"].
    """

    return list_all_tickers()


@make_tool
def get_company_overview_tool(ticker: str) -> Dict[str, str]:
    """Fetch basic information about a company.

    Args:
        ticker: Stock ticker symbol, e.g. "REG".

    Returns:
        A dictionary with keys:
            id   – internal numeric company identifier (int)
            name – full legal entity name (str)
    """

    return get_company_overview(ticker)


@make_tool
def get_company_id_tool(ticker: str) -> int:
    """Translate a ticker into the internal company_id used by the database.

    Args:
        ticker: Stock ticker symbol.

    Returns:
        Integer company_id suitable for the other tools.
    """

    return get_company_id(ticker)


@make_tool
def get_outstanding_shares_tool(company_id: int, as_of_date: str) -> int:
    """Number of shares outstanding for a company on a specific date.

    Args:
        company_id: Internal numeric company identifier obtained from
            ``get_company_id_tool``.
        as_of_date: Date string in ISO format ``YYYY-MM-DD`` (e.g. "2008-02-29").

    Returns:
        Integer share count.
    """

    return get_outstanding_shares(company_id, as_of_date)


@make_tool
def get_registered_holders_tool(company_id: int, as_of_date: str) -> int:
    """Number of registered shareholders for a company on a specific date.

    Args:
        company_id: Internal numeric company identifier.
        as_of_date: Date string in ISO format ``YYYY-MM-DD``.

    Returns:
        Integer count of registered holders.
    """

    return get_registered_holders(company_id, as_of_date)


@make_tool
def calculate_average_shares_per_holder_tool(shares: int, holders: int) -> int:
    """Compute ``shares // holders`` using floor-division.

    Args:
        shares: Number of shares outstanding.
        holders: Number of registered holders (must be > 0).

    Returns:
        Integer result of ``shares // holders``.
    """

    return calculate_average_shares_per_holder(shares, holders)


@make_tool
def get_closing_price_on_date_tool(ticker: str, trade_date: str) -> float:
    """Retrieve the daily closing price for a given ticker on *trade_date*.

    NOTE: This tool is **not required** for the target question – provided only
    as potential distraction.

    Args:
        ticker: Stock ticker symbol.
        trade_date: Date string in ISO format ``YYYY-MM-DD``.

    Returns:
        Closing price as a float.
    """

    return get_closing_price_on_date(ticker, trade_date)


###############################################################################
# 🤖 Helper – build a ToolCallingAgent wired to our tools                     #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return the smolagents ``ToolCallingAgent``.

    Args:
        model_name: OpenAI chat-model name (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key (can be ``None`` if set in env variable).
        api_base: Alternate OpenAI base URL (optional).

    Returns:
        Configured ``ToolCallingAgent`` instance ready for ``run()``.
    """

    tool_objects = [
        list_all_tickers_tool,
        get_company_overview_tool,
        get_company_id_tool,
        get_outstanding_shares_tool,
        get_registered_holders_tool,
        calculate_average_shares_per_holder_tool,
        get_closing_price_on_date_tool,  # distraction tool
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# 🚀 CLI entry-point                                                         #
###############################################################################


def main() -> None:  # noqa: D401 – imperative CLI entry point
    """Run the agent with a system-prompt and save its answer + reasoning."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"))
    args = parser.parse_args()

    # -------------------------------------------------------------
    # 1️⃣  Read system prompt
    # -------------------------------------------------------------
    prompt_text = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # -------------------------------------------------------------
    # 2️⃣  Build & run agent
    # -------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(prompt_text)

    answer_text = str(result.output).strip()

    # -------------------------------------------------------------
    # 3️⃣  Persist outputs
    # -------------------------------------------------------------
    Path(args.output).write_text(answer_text, encoding="utf-8")

    verbose_payload = {
        "final_output": answer_text,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
