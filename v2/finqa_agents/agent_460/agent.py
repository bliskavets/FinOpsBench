import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

from smolagents.models import OpenAIModel  # type: ignore
from smolagents import Tool, ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
import tools_augmented as t

# ---------------------------------------------------------------------------
#                           Tool wrappers
# ---------------------------------------------------------------------------
# NOTE:   The *smolagents* library parses Google-style docstrings to build the
#         JSON schema that is passed to the model.  Therefore **every**
#         argument must be documented in the "Args:" section or an exception
#         will be raised at import time.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_gl_accounts_tool(account_type: Optional[str] = None) -> List[str]:
    """Return canonical general-ledger account names.

    Args:
        account_type (str, optional): If supplied, restrict the result to the
            given account type such as "asset", "contra_asset", or
            "liability".  If *None*, no filtering is performed.

    Returns:
        List[str]: A list of canonical account names sorted alphabetically.
    """
    return t.list_all_gl_accounts(account_type)


@_make_tool
def get_aliases_for_account_tool(account_name: str) -> List[str]:
    """List all aliases / abbreviations for a canonical account name.

    Args:
        account_name (str): The canonical general-ledger account name for which
            aliases should be returned.

    Returns:
        List[str]: A list of alias strings sorted alphabetically.
    """
    return t.get_aliases_for_account(account_name)


@_make_tool
def resolve_account_from_alias_tool(alias: str) -> str:
    """Resolve an alias back to its canonical account name.

    Args:
        alias (str): An alias or abbreviation of a GL account, for example
            "Acc. Depr & Amort.".

    Returns:
        str: The canonical account name that the alias refers to.
    """
    return t.resolve_account_from_alias(alias)


@_make_tool
def get_balance_for_year_tool(account_name: str, fiscal_year: int) -> int:
    """Fetch the period-end balance for the given account and fiscal year.

    Args:
        account_name (str): Canonical GL account name.
        fiscal_year (int): Four-digit fiscal year, e.g. 2005.

    Returns:
        int: The stored balance in thousands of US dollars (may be negative).
    """
    return t.get_balance_for_year(account_name, fiscal_year)


@_make_tool
def compute_year_over_year_change_tool(account_name: str, newer_year: int, older_year: int) -> int:
    """Compute the absolute year-over-year change in a balance.

    Args:
        account_name (str): Canonical GL account name.
        newer_year (int): The more recent fiscal year.
        older_year (int): The earlier fiscal year that will be subtracted.

    Returns:
        int: |balance(newer_year)| − |balance(older_year)|.  For contra-asset
        accounts such as accumulated depreciation, this equals the current-year
        expense.
    """
    return t.compute_year_over_year_change(account_name, newer_year, older_year)


@_make_tool
def list_years_with_data_tool(account_name: str) -> List[int]:
    """List all fiscal years that have a stored balance for the account.

    Args:
        account_name (str): Canonical GL account name.

    Returns:
        List[int]: Sorted list of year-end dates present in the database.
    """
    return t.list_years_with_data(account_name)


@_make_tool
def get_random_financial_glossary_term_tool() -> str:
    """Return a random finance glossary term (primarily a decoy).

    Args:
        None

    Returns:
        str: A randomly selected finance term.
    """
    return t.get_random_financial_glossary_term()


# ---------------------------------------------------------------------------
#                       Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to all defined tools.

    Args:
        model_name (str): Underlying chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (str, optional): API key for the model provider.
        api_base (str, optional): Alternate base URL for the provider (if any).

    Returns:
        ToolCallingAgent: Configured agent ready for interaction.
    """

    tool_objects: List[Tool] = [
        list_all_gl_accounts_tool,
        get_aliases_for_account_tool,
        resolve_account_from_alias_tool,
        get_balance_for_year_tool,
        compute_year_over_year_change_tool,
        list_years_with_data_tool,
        get_random_financial_glossary_term_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # ample margin; optimal plan needs ~3
        verbosity_level=20,    # include reasoning traces in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#                             CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-enabled LLM agent on the depreciation question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model")
    parser.add_argument("--api_base", default=None, help="Optional alternate base URL for the API")
    parser.add_argument("--output", required=True, help="Path to file that will contain the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to JSON file with full reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and execute
    agent: ToolCallingAgent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_response = agent.run(system_prompt)

    # 3️⃣  Persist results
    final_answer: str = str(agent_response.output).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        # Some message objects have a .model_dump method (pydantic); fall back to str otherwise
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_response.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
