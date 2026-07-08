import argparse
import json
import dataclasses
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented tool-set)                         
# ---------------------------------------------------------------------------
import tools_augmented as t

###############################################################################
# Tool wrappers (public – exposed to the LLM)                                 #
###############################################################################


@_make_tool
def search_companies(keyword: str) -> List[Dict[str, Any]]:
    """Find companies whose name contains *keyword* (case-insensitive).

    Args:
        keyword: A fragment of the company name to look for (case-insensitive).

    Returns:
        A list of dictionaries, each with keys ``company_id`` and ``name``.
    """
    return t.search_companies(keyword)


@_make_tool
def get_company_accounts(company_id: int, account_type: Optional[str] = None) -> List[Dict[str, Any]]:
    """List all accounts that belong to a company.

    Args:
        company_id: Numeric identifier of the company (as returned by
            ``search_companies``).
        account_type: Optional filter such as ``"Money Pool"``.  When ``None``
            (default) all accounts are returned.

    Returns:
        A list of account dictionaries.  Each dictionary contains
        ``account_id``, ``account_type``, ``code`` and ``description`` keys.
    """
    return t.get_company_accounts(company_id, account_type)


@_make_tool
def list_money_pool_account_ids(company_id: int) -> List[int]:
    """Return the *Money-Pool* account IDs for a company.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        A list of integer ``account_id`` values.  The list can be empty if the
        company has no money-pool accounts.
    """
    return t.list_money_pool_account_ids(company_id)


@_make_tool
def get_account_yearly_balance(account_id: int, year: int) -> int:
    """Retrieve the balance for an account in a specific year.

    Args:
        account_id: The unique identifier for the account.
        year: Four-digit fiscal year (e.g. ``2016``).

    Returns:
        The receivable balance *in thousands of dollars* for the given year.
    """
    return t.get_account_yearly_balance(account_id, year)


@_make_tool
def get_account_balances_range(account_id: int, start_year: int, end_year: int) -> Dict[int, int]:
    """Return balances for a consecutive range of years.

    Args:
        account_id: The unique identifier for the account.
        start_year: Inclusive lower bound of the fiscal year range.
        end_year: Inclusive upper bound of the fiscal year range.

    Returns:
        A mapping ``year → amount_thousands`` for every year present between the
        bounds (inclusive).  Years without data are omitted.
    """
    return t.get_account_balances_range(account_id, start_year, end_year)


@_make_tool
def compute_year_over_year_change(account_id: int, base_year: int, compare_year: int) -> int:
    """Compute the change in balance between two years.

    Args:
        account_id: The unique identifier for the account.
        base_year: The earlier year (subtrahend).
        compare_year: The later year (minuend).

    Returns:
        ``compare_year_balance − base_year_balance`` (in thousands of dollars).
        A negative result indicates a decrease.
    """
    return t.compute_year_over_year_change(account_id, base_year, compare_year)

# -----------------------  Extra / distraction tools  ----------------------- #


@_make_tool
def get_credit_facility_outstanding(company_id: int, year: int) -> int:
    """Return outstanding credit-facility balance (decoy).

    Args:
        company_id: Numeric identifier of the company.
        year: Four-digit fiscal year of interest.

    Returns:
        Outstanding balance for the company’s *credit-facility* account in the
        given year, expressed in thousands of dollars.  If no data exists,
        ``0`` is returned.
    """
    return t.get_credit_facility_outstanding(company_id, year)


@_make_tool
def list_all_account_types() -> List[str]:
    """List every distinct ``account_type`` present in the database.

    Returns:
        A sorted list of account-type strings (e.g. ``"Money Pool"``,
        ``"Credit Facility"``).
    """
    return t.list_all_account_types()

###############################################################################
# Helper – build the ToolCallingAgent                                        #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to all public tools.

    Args:
        model_name: Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the chosen provider (OpenAI-compatible).
        api_base: Optional custom base URL for the API.

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """

    tool_list: List[Tool] = [
        search_companies,
        get_company_accounts,
        list_money_pool_account_ids,
        get_account_yearly_balance,
        get_account_balances_range,
        compute_year_over_year_change,
        get_credit_facility_outstanding,
        list_all_account_types,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning in verbose JSON output
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def _serialize_run_result(result: Any) -> Dict[str, Any]:
    """Convert smolagents ``RunResult`` (or any object) into a JSON serialisable ``dict``."""
    if dataclasses.is_dataclass(result):
        return dataclasses.asdict(result)
    if hasattr(result, "__dict__"):
        try:
            return json.loads(json.dumps(result.__dict__, default=str))
        except TypeError:
            # Last-resort: string representation
            return {"repr": str(result)}
    return {"repr": str(result)}


def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (money-pool question)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning / tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional API base URL (Azure / local gateway)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_data = _serialize_run_result(run_result)
    Path(args.output_verbose).write_text(json.dumps(verbose_data, indent=2, default=str))


if __name__ == "__main__":
    main()
