import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation infra will install it
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with:   pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_account_names,
    get_account_id_by_name,
    list_fiscal_years,
    get_transaction_amount,
    compute_percentage_change,
    get_total_sales_revenue,               # distraction
    get_warranty_reserve_yearly_snapshot,  # distraction
)

# ============================== TOOL WRAPPERS ==============================
# We wrap every domain function with @tool so that *smolagents* can automatically
# derive a JSON schema for the function call.  The docstring **must** provide a
# description for every argument – otherwise smolagents raises an exception.
# ===========================================================================


@_tool
def list_account_names_tool() -> List[str]:
    """Return all general-ledger account names in alphabetical order."""

    return list_account_names()


@_tool
def get_account_id_by_name_tool(account_name: str) -> int:
    """Translate a human-readable account name into its numeric identifier.

    Args:
        account_name (str): The exact name of the account (e.g. "Warranty Reserve").

    Returns:
        int: Internal id of the account in the database.
    """

    return get_account_id_by_name(account_name)


@_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal-year labels that exist in the database (ascending)."""

    return list_fiscal_years()


@_tool
def get_transaction_amount_tool(year: int, txn_type: str, account_name: str) -> float:
    """Fetch the amount (in thousands USD) for *txn_type* of *account_name* in *year*.

    Args:
        year (int): Fiscal year of interest (e.g. 2006).
        txn_type (str): One of "opening", "addition", "repair", "closing".
        account_name (str): Human-readable account name (e.g. "Warranty Reserve").

    Returns:
        float: The requested amount expressed in thousands of dollars.
    """

    return get_transaction_amount(year, txn_type, account_name)


@_tool
def compute_percentage_change_tool(begin_balance: float, end_balance: float) -> str:
    """Return the percentage change from *begin_balance* to *end_balance*.

    Args:
        begin_balance (float): Balance at the beginning of the period.
        end_balance (float): Balance at the end of the period.

    Returns:
        str: Percentage change rounded to one decimal place with a trailing "%"
             sign (e.g. "32.6%").
    """

    return compute_percentage_change(begin_balance, end_balance)


# --------------------- Distraction / non-essential tools --------------------


@_tool
def get_total_sales_revenue_tool(year: int) -> float:
    """Return total *sales* revenue for the given year (irrelevant to task).

    Args:
        year (int): Fiscal year label.

    Returns:
        float: Total revenue in USD.
    """

    return get_total_sales_revenue(year)


@_tool
def get_warranty_reserve_yearly_snapshot_tool(year: int) -> dict:
    """Return a mapping {txn_type → amount} for Warranty Reserve in *year*.

    Args:
        year (int): Fiscal year label.

    Returns:
        dict: Keys are transaction types; values are amounts (thousands USD).
    """

    return get_warranty_reserve_yearly_snapshot(year)


# ============================== AGENT BUILDER ==============================

def _build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up with the toolset."""

    tool_objects = [
        list_account_names_tool,
        get_account_id_by_name_tool,
        list_fiscal_years_tool,
        get_transaction_amount_tool,
        compute_percentage_change_tool,
        get_total_sales_revenue_tool,              # noise
        get_warranty_reserve_yearly_snapshot_tool,  # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ================================ CLI ENTRY ================================

def main() -> None:
    """Run the LLM agent and save both concise and verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the warranty-reserve QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Alternative inference base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent ---------------------------------------------------
    agent = _build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Serialise messages safely (fallback to str for non-serialisable objs)
    def _safe_jsonable(obj: Any) -> Any:  # noqa: ANN401 – helper accepts any
        try:
            json.dumps(obj)
            return obj  # already JSON-serialisable
        except TypeError:
            return str(obj)

    messages_serialisable: List[Any] = [_safe_jsonable(m) for m in run_result.messages]

    # 4️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"answer": final_answer, "messages": messages_serialisable}, indent=2)
    )


if __name__ == "__main__":
    main()
