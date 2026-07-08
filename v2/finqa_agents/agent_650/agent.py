import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for this script. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_ticker,
    list_dividend_events_for_year,
    quarter_from_date,
    compute_percentage_truncate,
    get_latest_dividend_amount,
    get_corporate_actions,
)

###############################################################################
# Tool wrappers – every function is wrapped so that the LLM can invoke it.   #
# IMPORTANT:  smolagents relies on Google-style docstrings that explicitly    #
#             document every parameter.  Without them JSON-schema generation  #
#             fails (this is the issue we are fixing in this revision).      #
###############################################################################

@make_tool
def find_company_id_by_ticker_tool(ticker: str) -> int:
    """Return the internal *company_id* that corresponds to a stock ticker.

    Args:
        ticker: Stock-market ticker symbol (e.g., "XYZ").

    Returns:
        The integer primary-key used inside the database for that company.
    """
    return find_company_id_by_ticker(ticker)


@make_tool
def list_dividend_events_for_year_tool(company_id: int, year: int) -> List[dict]:
    """List every dividend that *company_id* declared during *year*.

    Args:
        company_id: The internal identifier obtained from ``find_company_id_by_ticker``.
        year: Calendar year to query (e.g., 2014).

    Returns:
        A list of dictionaries sorted by declaration date. Each dict contains
        the keys ``amount`` (float) and ``declaration_date`` (YYYY-MM-DD).
    """
    return list_dividend_events_for_year(company_id, year)


@make_tool
def quarter_from_date_tool(date_iso: str) -> int:
    """Convert an ISO date string to its calendar quarter (1‒4).

    Args:
        date_iso: A date in the form ``YYYY-MM-DD``.

    Returns:
        1, 2, 3, or 4 depending on the month component of *date_iso*.
    """
    return quarter_from_date(date_iso)


@make_tool
def compute_percentage_truncate_tool(numerator: float, denominator: float) -> str:
    """Compute *numerator* as a percentage of *denominator* (truncated).

    Args:
        numerator: The value that represents the *part* (e.g., Q4 dividend).
        denominator: The value that represents the *whole* (e.g., Q1 dividend).

    Returns:
        A string such as "158%" where the decimal portion has been discarded.
    """
    return compute_percentage_truncate(numerator, denominator)

# ------------------------------
# Optional / distraction tools
# ------------------------------

@make_tool
def get_latest_dividend_amount_tool(company_id: int) -> float:
    """Fetch the most recent dividend amount declared by a company.

    Args:
        company_id: Database identifier of the company.

    Returns:
        Dividend amount (USD per share) for the most recently *declared* dividend.
    """
    return get_latest_dividend_amount(company_id)


@make_tool
def get_corporate_actions_tool(company_id: int) -> list:
    """Return corporate actions (buybacks, splits, etc.) for the company.

    Args:
        company_id: Internal company identifier.

    Returns:
        A list of tuples: (action_type, announcement_date, notional_amount).
    """
    return get_corporate_actions(company_id)

###############################################################################
# Helper to assemble the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our tool wrappers.

    Args:
        model_name: Chat model ID understood by *smolagents* (e.g., ``gpt-3.5-turbo-0613``).
        api_key: API key for the model provider (passed through to the backend).
        api_base: Alternative base URL, if using an OpenAI-compatible self-hosted endpoint.

    Returns:
        A fully configured ``ToolCallingAgent`` ready to run.
    """

    tools: List[Tool] = [
        find_company_id_by_ticker_tool,
        list_dividend_events_for_year_tool,
        quarter_from_date_tool,
        compute_percentage_truncate_tool,
        get_latest_dividend_amount_tool,
        get_corporate_actions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,           # more than enough for the optimal plan
        verbosity_level=1,      # keep console output concise
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the dividend-question agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM provider")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool-call trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Store the full interaction for later inspection.  Because ``result.messages``
    # may contain Pydantic objects that are not directly serialisable, convert
    # them to plain dicts or strings first.
    serialised_messages = []
    for m in result.messages:
        try:
            serialised_messages.append(m.model_dump())  # type: ignore[attr-defined]
        except Exception:
            serialised_messages.append(str(m))

    Path(args.output_verbose).write_text(
        json.dumps({"output": final_answer, "messages": serialised_messages}, indent=2)
    )


if __name__ == "__main__":
    main()
