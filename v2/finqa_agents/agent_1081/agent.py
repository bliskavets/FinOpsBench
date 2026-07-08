import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (assumed to be present in the evaluation
# environment).  The helper ``make_tool`` decorator converts plain Python
# functions into JSON-schema compliant tool-descriptions for the LLM.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – will fail fast during eval
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via\n"
        "    pip install smolagents\n"
        "before executing agent.py"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions that actually talk to the SQLite database.
# They live in tools_augmented.py created earlier in the pipeline.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_accounts,
    get_account_id_by_name,
    get_account_category,
    get_beginning_balance,
    calculate_percent_change,
    get_total_transactions,
)

###############################################################################
# 🛠️  Wrap raw helpers with JSON-schema aware decorators so the LLM can call
#     them.  Each wrapper forwards the call verbatim but *must* include a
#     complete Google-style docstring so smolagents can derive the schema.
###############################################################################


@make_tool
def list_all_accounts_tool() -> List[str]:
    """Return the names of every general-ledger account.

    Returns:
        List[str]: A list containing every account name sorted alphabetically.
    """

    return list_all_accounts()


@make_tool
def get_account_id_by_name_tool(account_name: str) -> int:
    """Resolve an account’s internal identifier.

    Args:
        account_name (str): Exact ledger account name (e.g., "Cash and Cash Equivalents").

    Returns:
        int: The numeric ``account_id`` corresponding to *account_name*.
    """

    return get_account_id_by_name(account_name)


@make_tool
def get_account_category_tool(account_name: str) -> str:
    """Return the category (Asset, Liability, etc.) of an account.

    Args:
        account_name (str): Exact ledger account name whose category is requested.

    Returns:
        str: The account’s category as stored in the database.
    """

    return get_account_category(account_name)


@make_tool
def get_beginning_balance_tool(account_id: int, year: int) -> float:
    """Fetch the beginning-of-year balance for an account.

    Args:
        account_id (int): Internal identifier obtained from ``get_account_id_by_name``.
        year (int): Fiscal year of interest (e.g., 2017).

    Returns:
        float: The beginning-of-year balance (in millions of USD).
    """

    return get_beginning_balance(account_id, year)


@make_tool
def calculate_percent_change_tool(previous_balance: float, current_balance: float) -> float:
    """Compute the percent change from *previous_balance* to *current_balance*.

    Args:
        previous_balance (float): The earlier period’s balance.
        current_balance (float): The later period’s balance.

    Returns:
        float: Percentage change.  Negative values indicate a decline.
    """

    return calculate_percent_change(previous_balance, current_balance)


@make_tool
def get_total_transactions_tool(account_name: str, year: int) -> float:
    """Aggregate the absolute value of all transactions for an account/year.

    This function is *not required* for the target question but is available
    to the agent and therefore needs a proper schema.

    Args:
        account_name (str): Exact ledger account name.
        year (int): Fiscal year to aggregate.

    Returns:
        float: Sum of absolute transaction amounts (in millions of USD).
    """

    return get_total_transactions(account_name, year)


###############################################################################
# Helper: build the ToolCallingAgent instance wired to our tool objects
###############################################################################

def _build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name (str, optional): OpenAI model id. Defaults to ``gpt-3.5-turbo-0613``.
        api_key (Optional[str], optional): OpenAI (or Azure OpenAI) API key.
        api_base (Optional[str], optional): Alternative base URL for Azure deployments.

    Returns:
        ToolCallingAgent: Configured agent instance ready for ``run``.
    """

    tools = [
        list_all_accounts_tool,
        get_account_id_by_name_tool,
        get_account_category_tool,
        get_beginning_balance_tool,
        calculate_percent_change_tool,
        get_total_transactions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning chain
        return_full_result=True,
    )


###############################################################################
# Utility: convert smolagents ChatMessage objects → JSON-serialisable dicts
###############################################################################

def _message_to_jsonable(msg: Any) -> Dict[str, Any]:
    """Convert a smolagents ChatMessage into a plain-dict representation."""

    payload: Dict[str, Any] = {
        "role": getattr(msg, "role", None),
    }

    if getattr(msg, "content", None) is not None:
        payload["content"] = msg.content
    if getattr(msg, "name", None) is not None:
        payload["name"] = msg.name
    if getattr(msg, "function_call", None) is not None:
        payload["function_call"] = msg.function_call

    return payload


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the QA agent on the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the allowance-decline QA agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument("--output", required=True, help="File to store the agent's answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history",
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use"
    )
    parser.add_argument("--api_key", default=None, help="OpenAI / Azure OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the final plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose artefacts (reasoning chain & tool calls)
    messages_json = [_message_to_jsonable(m) for m in result.messages]
    verbose_payload = {"output": result.output, "messages": messages_json}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
