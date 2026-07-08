import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers pulled from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_account_names,
    find_account_id,
    get_ending_balance,
    get_beginning_balance,
    get_total_charges,
    get_total_deductions,
    compute_percentage_change,
    format_percentage,
    list_derivative_contract_ids,
    get_derivative_contract_fair_value,
)

################################################################################
# 1️⃣  Wrap every public helper in a `@tool` so the LLM can invoke it.
#     Each docstring **MUST** document every argument & return value –
#     this is required by `smolagents` so that JSON-schemas can be generated.
################################################################################

@_make_tool
def list_account_names_tool() -> List[str]:
    """Return every GL account name.

    Returns:
        List[str]: An alphabetically sorted list of account names.
    """
    return list_account_names()


@_make_tool
def find_account_id_tool(account_name: str) -> int:
    """Resolve the numeric *account_id* for a given account name.

    Args:
        account_name (str): The exact name of the account as it appears in
            the chart of accounts (e.g., "Allowance for Doubtful Accounts").

    Returns:
        int: The internal surrogate key for the requested account.
    """
    return find_account_id(account_name)


@_make_tool
def get_ending_balance_tool(account_id: int, year: int) -> float:
    """Return the ending balance for an account/year combo.

    Args:
        account_id (int): The numeric account identifier.
        year (int): Fiscal year (e.g., 2007).

    Returns:
        float: Ending balance in **millions** of USD.
    """
    return get_ending_balance(account_id, year)


@_make_tool
def get_beginning_balance_tool(account_id: int, year: int) -> float:
    """Return the beginning balance for an account/year combo.

    Args:
        account_id (int): The numeric account identifier.
        year (int): Fiscal year.

    Returns:
        float: Beginning balance in millions of USD.
    """
    return get_beginning_balance(account_id, year)


@_make_tool
def get_total_charges_tool(account_id: int, year: int) -> float:
    """Return total *charges* posted to an account for the specified year.

    Args:
        account_id (int): Account identifier.
        year (int): Fiscal year.

    Returns:
        float: Aggregate charges (millions of USD).
    """
    return get_total_charges(account_id, year)


@_make_tool
def get_total_deductions_tool(account_id: int, year: int) -> float:
    """Return total *deductions* from an account for the specified year.

    Args:
        account_id (int): Account identifier.
        year (int): Fiscal year.

    Returns:
        float: Aggregate deductions (millions of USD).
    """
    return get_total_deductions(account_id, year)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change between two numbers.

    Args:
        old_value (float): Baseline value.
        new_value (float): Subsequent value.

    Returns:
        float: Percentage change *without* rounding (positive -> increase,
        negative -> decrease).
    """
    return compute_percentage_change(old_value, new_value)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric percentage for presentation.

    Args:
        value (float): A raw percentage value (e.g., -9.615...).

    Returns:
        str: Percentage rounded to the nearest whole number, sign-prefixed,
        suffixed with "%" (e.g., "-10%", "+5%", "0%").
    """
    return format_percentage(value)

################################################################################
# 2️⃣  Distractor tools (not needed for the optimal answer)
################################################################################

@_make_tool
def list_derivative_contract_ids_tool() -> List[int]:
    """Return all derivative contract IDs (noise).

    Returns:
        List[int]: A list of numeric contract identifiers.
    """
    return list_derivative_contract_ids()


@_make_tool
def get_derivative_contract_fair_value_tool(contract_id: int) -> float:
    """Return the fair value (in millions) of a derivative contract.

    Args:
        contract_id (int): The contract identifier as returned by
            `list_derivative_contract_ids_tool()`.

    Returns:
        float: The mark-to-market fair value in millions of USD.
    """
    return get_derivative_contract_fair_value(contract_id)

################################################################################
# 3️⃣  Helper to build the ToolCallingAgent
################################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble the ToolCallingAgent wired to our tool wrappers.

    Args:
        model_name (str, optional): Chat-model name. Defaults to OpenAI's
            `gpt-3.5-turbo-0613`.
        api_key (Optional[str], optional): Provider API key.
        api_base (Optional[str], optional): Custom base URL (Azure, etc.).

    Returns:
        ToolCallingAgent: A fully-configured smolagents agent ready to run.
    """

    tool_objects = [
        list_account_names_tool,
        find_account_id_tool,
        get_ending_balance_tool,
        get_beginning_balance_tool,
        get_total_charges_tool,
        get_total_deductions_tool,
        compute_percentage_change_tool,
        format_percentage_tool,
        list_derivative_contract_ids_tool,
        get_derivative_contract_fair_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

################################################################################
# 4️⃣  CLI entry-point
################################################################################


def main() -> None:
    """Run the LLM agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Load system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Build and run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = str(run_result.output).strip()

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Store verbose JSON with messages & tool calls for debugging purposes.
    verbose_dump = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_dump, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()