import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents imports ---------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for this script to run. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions (augmented toolbox) ------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_transactions as _list_all_transactions,
    get_transaction_id as _get_transaction_id,
    list_components as _list_components,
    sum_components_amount as _sum_components_amount,
    get_parties as _get_parties,
    list_payment_schedule as _list_payment_schedule,
    compute_percentage as _compute_percentage,
)

###############################################################################
# -------------------  Thin wrappers turning them into Tools  --------------- #
###############################################################################

@make_tool
def list_all_transactions() -> List[str]:
    """Return the names of all M&A transactions stored in the knowledge base.

    Returns:
        A list of transaction names sorted alphabetically.
    """
    return _list_all_transactions()


@make_tool
def get_transaction_id(transaction_name: str) -> int:
    """Return the internal numeric id for a given transaction.

    Args:
        transaction_name: Exact name of the transaction as returned by
            `list_all_transactions()`.

    Returns:
        The *integer* primary-key id that uniquely identifies the deal inside
        the database.
    """
    return _get_transaction_id(transaction_name)


@make_tool
def list_components(transaction_id: int) -> List[Dict[str, Any]]:
    """List all consideration components for a transaction.

    Args:
        transaction_id: The numeric id obtained from `get_transaction_id()`.

    Returns:
        A list of dictionaries, each describing a component with keys
        `id, component_type, component_subtype, payment_timing, amount_thousands`.
    """
    return _list_components(transaction_id)


@make_tool
def sum_components_amount(
    transaction_id: int,
    component_type: Optional[str] = None,
    payment_timing: Optional[str] = None,
) -> int:
    """Aggregate *amount_thousands* that match the provided filters.

    Args:
        transaction_id: Numeric id of the deal.
        component_type: Optional filter such as ``"cash"`` or ``"contingent"``.
        payment_timing: Optional filter (``"immediate"``, ``"deferred"``, …).

    Returns:
        The summed amount expressed in **thousands of U.S. dollars**.
    """
    return _sum_components_amount(transaction_id, component_type, payment_timing)


@make_tool
def get_parties(transaction_id: int, role: Optional[str] = None) -> List[str]:
    """Return the party names associated with a transaction.

    Args:
        transaction_id: Numeric id of the deal.
        role: Optional role filter – one of ``"buyer"``, ``"seller"``,
            ``"advisor"`` or ``"target"``.

    Returns:
        Sorted list of party names.
    """
    return _get_parties(transaction_id, role)


@make_tool
def list_payment_schedule(component_id: int) -> List[Dict[str, Any]]:
    """Return the payment-schedule rows for a consideration component.

    Args:
        component_id: Numeric id of the component (see `list_components()`).

    Returns:
        A list of dictionaries with keys `id, due_date, amount_thousands,
        paid_flag`.
    """
    return _list_payment_schedule(component_id)


@make_tool
def compute_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Compute ``numerator / denominator`` as a percentage string.

    Args:
        numerator: The numerator value (e.g., cash amount in thousands).
        denominator: The denominator value (e.g., total consideration).
        decimals: Number of decimal places to include (default **1**).

    Returns:
        A string such as ``"72.4%"``.
    """
    return _compute_percentage(numerator, denominator, decimals)

###############################################################################
# ---------------------------  Agent factory  ------------------------------ #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the finance-analysis toolset.

    Args:
        model_name: Identifier of the chat model to use.
        api_key: API key for the OpenAI-compatible endpoint.
        api_base: Optional custom base URL for the API.

    Returns:
        An initialised `ToolCallingAgent` ready to `run()` with a system prompt.
    """

    tool_funcs = [
        list_all_transactions,
        get_transaction_id,
        list_components,
        sum_components_amount,
        get_parties,
        list_payment_schedule,
        compute_percentage,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_funcs,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# ----------------------------  CLI wrapper  ------------------------------- #
###############################################################################

def main() -> None:
    """Entry-point for running the agent from the command line."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent on the synthetic environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to dump the agent's full reasoning / tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL, if any.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
