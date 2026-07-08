import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from the augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_by_ticker,
    get_programs_for_company_in_period,
    quarter_months,
    get_monthly_stat,
    calculate_amount_spent,
    get_daily_transactions,  # deliberate distractor
)

###############################################################################
#                           Thin wrappers for tools                           #
###############################################################################
# NOTE:  smolagents auto-generates the JSON schema for tool-calling strictly
#        from the *Google-style* docstring.  ALL parameters appearing in the
#        function signature **must** be documented under an "Args:" section
#        or the library will raise a `DocstringParsingException`.


@_make_tool
def list_companies_tool() -> List[tuple]:
    """Return basic metadata for every company in the dataset.

    Returns:
        A list of triples `(company_id, ticker, name)` sorted by `company_id`.
    """

    return list_companies()


@_make_tool
def get_company_by_ticker_tool(ticker: str) -> tuple:
    """Fetch company metadata given its stock-market ticker symbol.

    Args:
        ticker: Stock-market ticker symbol (e.g., "PNC").

    Returns:
        A tuple `(company_id, name)` for the requested ticker.
    """

    return get_company_by_ticker(ticker)


@_make_tool
def get_programs_for_company_in_period_tool(
    company_id: int, period_start: str, period_end: str
) -> List[int]:
    """List buy-back programme IDs that overlap a given date window.

    Args:
        company_id: Identifier returned by `get_company_by_ticker_tool`.
        period_start: Inclusive window start in ISO format ``YYYY-MM-DD``.
        period_end:   Inclusive window end   in ISO format ``YYYY-MM-DD``.

    Returns:
        A list of integer programme IDs active at any point in the window.
    """

    return get_programs_for_company_in_period(
        company_id, period_start=period_start, period_end=period_end
    )


@_make_tool
def quarter_months_tool(year: int, quarter: int) -> List[str]:
    """Return the three month strings that compose a calendar quarter.

    Args:
        year:    Calendar year (e.g., ``2016``).
        quarter: Quarter number in the range 1–4.

    Returns:
        The list `["YYYY-MM", "YYYY-MM", "YYYY-MM"]` for the quarter.
    """

    return quarter_months(year, quarter)


@_make_tool
def get_monthly_stat_tool(program_id: int, month: str) -> tuple:
    """Retrieve monthly repurchase statistics for one programme.

    Args:
        program_id: Repurchase programme identifier.
        month:      Month in ISO ``YYYY-MM`` format.

    Returns:
        A tuple `(shares_thousands, average_price)`.
    """

    return get_monthly_stat(program_id, month)


@_make_tool
def calculate_amount_spent_tool(shares_thousands: float, average_price: float) -> float:
    """Compute cash outflow for a given (shares, price) pair.

    Args:
        shares_thousands: Number of shares repurchased **in thousands**.
        average_price:    Average price per share in USD.

    Returns:
        Dollars **in thousands** spent during the month.
    """

    return calculate_amount_spent(shares_thousands, average_price)


# ---------------------------------------------------------------------------
#  A *distractor* tool – not required for the optimal reasoning path
# ---------------------------------------------------------------------------
@_make_tool
def get_daily_transactions_tool(
    program_id: int, start_date: Optional[str] = None, end_date: Optional[str] = None
) -> List[tuple]:
    """Return granular trade-level data (mainly a distraction).

    Args:
        program_id:  Repurchase programme identifier.
        start_date:  Optional minimum trade date ``YYYY-MM-DD`` (inclusive).
        end_date:    Optional maximum trade date ``YYYY-MM-DD`` (inclusive).

    Returns:
        A list of tuples `(trade_date, shares, price)`.
    """

    return get_daily_transactions(program_id, start_date=start_date, end_date=end_date)


###############################################################################
#                               Agent factory                                 #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired to our finance tools.

    Args:
        model_name: OpenAI chat-model name (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:    OpenAI API key.
        api_base:   Optional non-default OpenAI base URL.

    Returns:
        A configured `ToolCallingAgent` ready for inference.
    """

    tool_objects: List[Tool] = [
        list_companies_tool,
        get_company_by_ticker_tool,
        get_programs_for_company_in_period_tool,
        quarter_months_tool,
        get_monthly_stat_tool,
        calculate_amount_spent_tool,
        get_daily_transactions_tool,  # intentional distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
#                                CLI                                          #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on a system prompt and save both answer and trace."""

    parser = argparse.ArgumentParser(description="Run the share-repurchase QA agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file capturing the agent's reasoning trail"
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via OpenAI API"
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional non-default OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Create and invoke agent ------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()