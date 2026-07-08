import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents dependency ------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:
    raise ImportError(
        "The 'smolagents' package is required for this script. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from the augmented toolkit) -------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_loans,
    get_loan_id,
    sum_transactions_by_type,
    list_transactions,
    get_ending_balance_billion,
    convert_million_to_dollars,
    convert_billion_to_dollars,
    calculate_percentage,
    total_interest_paid,
    total_fees_paid,
)

# ---------------------------------------------------------------------------
# Tool wrappers --------------------------------------------------------------
# ---------------------------------------------------------------------------


@_tool
def list_available_loans_tool() -> List[str]:
    """Return an alphabetically-sorted list with the names of all loans.

    Returns:
        list[str]: Names of every loan present in the synthetic finance
        database, sorted in ascending (A→Z) order.
    """
    return list_available_loans()


@_tool
def get_loan_id_tool(loan_name: str) -> int:
    """Retrieve the internal numeric identifier for a given loan.

    Args:
        loan_name (str): The *exact* loan name as stored in the database
            (e.g. "U.S. Term Loan Facility").

    Returns:
        int: The primary-key value that uniquely identifies the requested loan.
    """
    return get_loan_id(loan_name)


@_tool
def sum_transactions_by_type_tool(loan_name: str, year: int, tx_type: str) -> float:
    """Aggregate the total amount of a specific transaction type.

    Args:
        loan_name (str): Name of the loan whose transactions are examined.
        year (int): Fiscal year to include in the aggregation (e.g. 2015).
        tx_type (str): Transaction category to sum – common values are
            "principal_payment", "interest_payment" or "fee".

    Returns:
        float: The aggregated amount *in millions of USD* for the requested
        filters.
    """
    return sum_transactions_by_type(loan_name, year, tx_type)


@_tool
def list_transactions_tool(loan_name: str, year: int) -> List[Dict[str, Any]]:
    """Return the full list of transactions for a loan in a given year.

    Args:
        loan_name (str): Name of the loan.
        year (int): Fiscal year of interest.

    Returns:
        list[dict]: Each dictionary contains ``tx_date`` (ISO str), ``tx_type``
        (str) and ``amount_million`` (float).
    """
    return list_transactions(loan_name, year)


@_tool
def get_ending_balance_billion_tool(loan_name: str, year: int) -> float:
    """Fetch the year-end outstanding balance for the specified loan.

    Args:
        loan_name (str): Name of the loan.
        year (int): Fiscal year whose ending balance is requested.

    Returns:
        float: Ending balance expressed **in billions of USD**.
    """
    return get_ending_balance_billion(loan_name, year)


@_tool
def convert_million_to_dollars_tool(millions: float) -> float:
    """Convert a value from millions of USD to plain dollars.

    Args:
        millions (float): Monetary figure expressed in millions (e.g. 2.5 means
            USD 2 500 000).

    Returns:
        float: The equivalent amount in plain dollars.
    """
    return convert_million_to_dollars(millions)


@_tool
def convert_billion_to_dollars_tool(billions: float) -> float:
    """Convert a value from billions of USD to plain dollars.

    Args:
        billions (float): Monetary figure expressed in billions (e.g. 1.2 means
            USD 1 200 000 000).

    Returns:
        float: The equivalent amount in plain dollars.
    """
    return convert_billion_to_dollars(billions)


@_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> str:
    """Compute *numerator* as a percentage of *denominator* and format nicely.

    Args:
        numerator (float): Part value (must be in the same units as
            ``denominator``).
        denominator (float): Whole value.

    Returns:
        str: Percentage formatted as a string (e.g. "20%" or "33.33%").
    """
    return calculate_percentage(numerator, denominator)


# ----------------------- Noise / distraction tools -------------------------

@_tool
def total_interest_paid_tool(loan_name: str, year: int) -> float:
    """Sum of interest payments (decoy helper).

    Args:
        loan_name (str): Name of the loan.
        year (int): Fiscal year.

    Returns:
        float: Total interest paid (in millions of USD).
    """
    return total_interest_paid(loan_name, year)


@_tool
def total_fees_paid_tool(loan_name: str, year: int) -> float:
    """Sum of miscellaneous fees (another decoy helper).

    Args:
        loan_name (str): Name of the loan.
        year (int): Fiscal year.

    Returns:
        float: Total fees paid (in millions of USD).
    """
    return total_fees_paid(loan_name, year)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent --------------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up to our finance toolset.

    Args:
        model_name (str): Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key (str | None): API key for the model provider.
        api_base (str | None): Optional custom base URL for the API endpoint.

    Returns:
        ToolCallingAgent: The configured agent ready to execute the task.
    """

    toolset = [
        list_available_loans_tool,
        get_loan_id_tool,
        sum_transactions_by_type_tool,
        list_transactions_tool,
        get_ending_balance_billion_tool,
        convert_million_to_dollars_tool,
        convert_billion_to_dollars_tool,
        calculate_percentage_tool,
        total_interest_paid_tool,
        total_fees_paid_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility to serialise ChatMessages so they can be dumped to JSON ------------
# ---------------------------------------------------------------------------

def _serialise_messages(msgs):
    """Convert ChatMessage objects into JSON-serialisable primitives."""
    serialised = []
    for m in msgs:
        try:
            serialised.append(m.dict())  # pydantic BaseModel
        except AttributeError:
            serialised.append(str(m))
    return serialised


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and save its answer & verbose execution trace."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model API")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose execution trace
    verbose_payload = {
        "output": result.output,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
