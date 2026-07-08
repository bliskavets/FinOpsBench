import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation environment should have it
    raise ImportError(
        "The 'smolagents' package is required. Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id_by_name,
    list_fiscal_periods,
    get_fiscal_period_id,
    list_account_types,
    get_account_id,
    get_account_balance,
    get_account_balance_by_names,
    calculate_absolute_change,
    calculate_percentage_change,
    get_random_inventory_level,
)

###############################################################################
#                    ─── Wrap helper functions as LLM tools ───               #
###############################################################################
# NOTE:  smolagents automatically derives the JSON schema for each tool from  #
#        the docstring.  Therefore every parameter **must** be documented.    #
###############################################################################


@make_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies available in the synthetic database.

    Returns:
        List[str]: Company names sorted alphabetically.
    """
    return list_companies()


@make_tool
def get_company_id_by_name_tool(exact_name: str) -> int:
    """Return the internal numeric company identifier.

    Args:
        exact_name (str): *Exact* company name as stored in the database.

    Returns:
        int: The company ID used internally by the database.
    """
    return get_company_id_by_name(exact_name)


@make_tool
def list_fiscal_periods_tool(company_id: int, period_type: str = "ANNUAL") -> List[Tuple[int, int]]:
    """List fiscal periods for a company.

    Args:
        company_id (int): Internal company identifier.
        period_type (str, optional): Either ``'ANNUAL'`` or ``'QUARTER'``. Defaults to ``'ANNUAL'``.

    Returns:
        List[Tuple[int, int]]: Each tuple holds ``(period_id, year)``.
    """
    return list_fiscal_periods(company_id, period_type)


@make_tool
def get_fiscal_period_id_tool(company_id: int, year: int, period_type: str = "ANNUAL") -> int:
    """Return the ID of a specific fiscal period.

    Args:
        company_id (int): Internal company ID.
        year (int): Fiscal year, e.g. 2004.
        period_type (str, optional): ``'ANNUAL'`` or ``'QUARTER'``. Defaults to ``'ANNUAL'``.

    Returns:
        int: Internal fiscal-period ID.
    """
    return get_fiscal_period_id(company_id, year, period_type)


@make_tool
def list_account_types_tool() -> List[str]:
    """Return all account-type names defined in the database.

    Returns:
        List[str]: Account-type names (e.g. *Cash & Cash Equivalents*).
    """
    return list_account_types()


@make_tool
def get_account_id_tool(company_id: int, account_type_name: str) -> int:
    """Return the account ID for a given company and account type.

    Args:
        company_id (int): Internal company identifier.
        account_type_name (str): Name of the account type (must match exactly).

    Returns:
        int: Internal account identifier.
    """
    return get_account_id(company_id, account_type_name)


@make_tool
def get_account_balance_tool(account_id: int, fiscal_period_id: int, balance_type: str) -> float:
    """Return a numeric balance for the specified account and period.

    Args:
        account_id (int): Internal account ID.
        fiscal_period_id (int): Internal fiscal-period ID.
        balance_type (str): Either ``'BEGINNING'`` or ``'END'`` (case-insensitive).

    Returns:
        float: Balance amount (in thousands of USD).
    """
    return get_account_balance(account_id, fiscal_period_id, balance_type)


@make_tool
def get_account_balance_by_names_tool(
    company_name: str,
    account_type_name: str,
    year: int,
    balance_type: str,
) -> float:
    """Convenience wrapper that uses *names* instead of IDs.

    Args:
        company_name (str): Exact company name.
        account_type_name (str): Name of the account type (e.g. *Cash & Cash Equivalents*).
        year (int): Fiscal year (e.g. 2004).
        balance_type (str): ``'BEGINNING'`` or ``'END'``.

    Returns:
        float: Requested balance (thousands of USD).
    """
    return get_account_balance_by_names(company_name, account_type_name, year, balance_type)


@make_tool
def calculate_absolute_change_tool(start_balance: float, end_balance: float) -> float:
    """Return the absolute change ``end − start``.

    Args:
        start_balance (float): Beginning balance.
        end_balance (float): Ending balance.

    Returns:
        float: Absolute change (negative indicates a decrease).
    """
    return calculate_absolute_change(start_balance, end_balance)


@make_tool
def calculate_percentage_change_tool(start_balance: float, end_balance: float) -> float:
    """Return the percentage change relative to *start* balance.

    Args:
        start_balance (float): Beginning balance.
        end_balance (float): Ending balance.

    Returns:
        float: Percentage change. Positive value means a decrease.
    """
    return calculate_percentage_change(start_balance, end_balance)


@make_tool
def get_random_inventory_level_tool(company_name: str, year: int) -> float:
    """Return a random inventory figure (irrelevant – included as distraction).

    Args:
        company_name (str): Exact company name.
        year (int): Fiscal year.

    Returns:
        float: Random inventory level (thousands of USD).
    """
    return get_random_inventory_level(company_name, year)


# List of all wrapped tools to expose to the agent.
TOOLS = [
    list_companies_tool,
    get_company_id_by_name_tool,
    list_fiscal_periods_tool,
    get_fiscal_period_id_tool,
    list_account_types_tool,
    get_account_id_tool,
    get_account_balance_tool,
    get_account_balance_by_names_tool,
    calculate_absolute_change_tool,
    calculate_percentage_change_tool,
    get_random_inventory_level_tool,
]

###############################################################################
#                            ─── Build the agent ───                          #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to our finance tools.

    Args:
        model_name (str): Chat-model ID (e.g. ``'gpt-3.5-turbo-0613'``).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready for `.run()`.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
#                                ───  CLI  ───                               #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point for running the agent via command line."""

    parser = argparse.ArgumentParser(description="Run the financial Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build and run agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)  # smolagents.structs.RunResult instance

    final_answer = run_result.output.strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Serialise full run result for later inspection (handle pydantic v1/v2)
    if hasattr(run_result, "model_dump"):
        verbose_payload = run_result.model_dump()
    elif hasattr(run_result, "dict"):
        verbose_payload = run_result.dict()
    else:
        verbose_payload = {"output": run_result.output, "raw": str(run_result)}

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
