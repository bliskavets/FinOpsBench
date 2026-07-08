import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_accounts,
    get_balance_snapshot,
    list_snapshots_for_year,
    get_open_and_close_balances,
    compute_percentage_growth,
    format_percentage,
    get_total_cash_flow,
)

###############################################################################
#                          TOOL WRAPPER DEFINITIONS                           #
# Each wrapper adds the metadata smolagents expects **and** provides          #
# argument / return descriptions so JSON schema generation succeeds.          #
###############################################################################


@make_tool
def search_accounts_tool(keyword: str) -> List[str]:
    """Search for account names containing *keyword*.

    Args:
        keyword: Case-insensitive substring to look for inside account names.

    Returns:
        A list of matching account names sorted alphabetically (case-insensitive).
    """
    return search_accounts(keyword)


@make_tool
def get_balance_snapshot_tool(account_name: str, snapshot_date: str) -> float:
    """Retrieve the balance for *account_name* on *snapshot_date*.

    Args:
        account_name: Exact name of the account as stored in the database.
        snapshot_date: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        The account balance recorded on that date.
    """
    return get_balance_snapshot(account_name, snapshot_date)


@make_tool
def list_snapshots_for_year_tool(account_name: str, year: int) -> List[Tuple[str, float]]:  # noqa: E501
    """List every balance snapshot for *account_name* within *year*.

    Args:
        account_name: Exact account name to inspect.
        year: Four-digit calendar year (e.g., 2015).

    Returns:
        A list of tuples `(date_iso_str, balance)` sorted chronologically.
    """
    return list_snapshots_for_year(account_name, year)


@make_tool
def get_open_and_close_balances_tool(account_name: str, year: int) -> Tuple[float, float]:
    """Convenience wrapper returning opening and closing balances.

    Args:
        account_name: Exact name of the account.
        year: Four-digit year whose Jan-01 and Dec-31 balances are requested.

    Returns:
        A tuple `(opening_balance, closing_balance)` for the specified year.
    """
    return get_open_and_close_balances(account_name, year)


@make_tool
def compute_percentage_growth_tool(start_balance: float, end_balance: float) -> float:
    """Compute percentage growth from *start_balance* to *end_balance*.

    Args:
        start_balance: Beginning-of-period balance.
        end_balance: End-of-period balance.

    Returns:
        Growth expressed as a raw percentage; e.g. 7.1 represents 7.1%.
    """
    return compute_percentage_growth(start_balance, end_balance)


@make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string.

    Args:
        value: Raw percentage value (e.g., 7.0866).
        decimals: Number of decimal places to include (default = 1).

    Returns:
        A human-readable percentage string such as "7.1%".
    """
    return format_percentage(value, decimals=decimals)

###############################################################################
# Optional / decoy tool – not required for the optimal reasoning path         #
###############################################################################


@make_tool
def get_total_cash_flow_tool(account_name: str, year: int) -> float:
    """Sum all cash-flow events for *account_name* within *year*.

    Args:
        account_name: Name of the account whose cash flows you wish to sum.
        year: Calendar year of interest.

    Returns:
        Total net cash flow (positive for net inflow, negative for net outflow).
    """
    return get_total_cash_flow(account_name, year)


# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent wired with our tools                     #
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the LLM to be used (e.g., "gpt-3.5-turbo-0613").
        api_key: API key for the LLM provider (if required).
        api_base: Alternate base URL for the provider (optional).

    Returns:
        A configured ToolCallingAgent ready to execute tool-augmented reasoning.
    """

    tools = [
        search_accounts_tool,
        get_balance_snapshot_tool,
        list_snapshots_for_year_tool,
        get_open_and_close_balances_tool,
        compute_percentage_growth_tool,
        format_percentage_tool,
        get_total_cash_flow_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,  # keep console output minimal; full trace in JSON
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
#                               CLI ENTRYPOINT                               #
# ---------------------------------------------------------------------------

def main() -> None:
    """Command-line entry point for running the agent end-to-end."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name passed to OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & execute
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    # Convert messages to JSON-serialisable structures when possible
    safe_messages = []
    for m in result.messages:
        try:
            safe_messages.append(m.model_dump())  # pydantic models
        except AttributeError:
            safe_messages.append(str(m))

    Path(args.output_verbose).write_text(json.dumps({"output": final_answer, "messages": safe_messages}, indent=2))


if __name__ == "__main__":
    main()
