import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Please install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_balance_sheet_items,
    get_balance_sheet_item_id,
    get_fiscal_year_id,
    get_amount_by_ids,
    get_balance,
    calculate_percentage_change,
    format_as_percentage,
    # Distractors (still exposed, but not required for the optimal path)
    get_total_debt,
    calculate_debt_to_cash_ratio,
    get_random_financial_quote,
)

###############################################################################
# Wrap every underlying function with @tool so the LLM can invoke them.      #
# Each docstring MUST explicitly describe *all* parameters; otherwise        #
# smolagents will refuse to build a JSON schema for the call.                #
###############################################################################

@tool
def list_balance_sheet_items_tool() -> List[str]:
    """Return a list with the names of *all* balance-sheet items in the database."""
    return list_balance_sheet_items()


@tool
def get_balance_sheet_item_id_tool(item_name: str) -> int:
    """Translate an item name into its internal numeric identifier.

    Args:
        item_name: The exact name of the balance-sheet item (snake_case).

    Returns:
        The integer *item_id* that uniquely identifies the requested item.
    """
    return get_balance_sheet_item_id(item_name)


@tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Convert a calendar *year* (e.g., 2013) into its surrogate key.

    Args:
        year: The fiscal year expressed as a four-digit integer.

    Returns:
        The integer *year_id* used internally by the database.
    """
    return get_fiscal_year_id(year)


@tool
def get_amount_by_ids_tool(year_id: int, item_id: int) -> float:
    """Return the amount (in millions USD) for a (year_id, item_id) pair.

    Args:
        year_id: Surrogate key that identifies the fiscal year.
        item_id: Surrogate key that identifies the balance-sheet item.

    Returns:
        The numeric amount stored in the database (millions USD).
    """
    return get_amount_by_ids(year_id, item_id)


@tool
def get_balance_tool(item_name: str, year: int) -> float:
    """Convenience helper that directly returns a balance for *(item_name, year)*.

    Args:
        item_name: Name of the balance-sheet line item.
        year:     Fiscal year (four-digit integer).

    Returns:
        Amount in millions of U.S. dollars.
    """
    return get_balance(item_name, year)


@tool
def calculate_percentage_change_tool(current_value: float, previous_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        current_value: The more recent value.
        previous_value: The earlier value (denominator).

    Returns:
        Percentage change, where negative means a decline.
    """
    return calculate_percentage_change(current_value, previous_value)


@tool
def format_as_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage as a string with a percent sign.

    Args:
        value:     Numeric percentage (e.g., -36.58).
        decimals:  Number of decimal places to keep in the output.

    Returns:
        A string like "-36.6%" or "12.3%".
    """
    return format_as_percentage(value, decimals)

# ---------------------------------------------------------------------------
#  Distraction / supplementary tools (not required for the optimal solution)
# ---------------------------------------------------------------------------

@tool
def get_total_debt_tool(year: int) -> float:
    """Return the *total debt* figure for the specified fiscal year.

    Args:
        year: Fiscal year.

    Returns:
        Total debt (millions USD).
    """
    return get_total_debt(year)


@tool
def calculate_debt_to_cash_ratio_tool(year: int) -> float:
    """Compute the Total-Debt-to-Cash ratio for a fiscal year.

    Args:
        year: Fiscal year.

    Returns:
        Debt-to-cash ratio (unit-less). Returns ∞ if cash is zero.
    """
    return calculate_debt_to_cash_ratio(year)


@tool
def get_random_financial_quote_tool() -> str:
    """Return a random motivational quote related to finance or investing."""
    return get_random_financial_quote()

###############################################################################
# Agent builder                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up with all the exposed tools.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key:    OpenAI API key.
        api_base:   Optional base URL for non-default OpenAI endpoints.

    Returns:
        A configured `ToolCallingAgent` instance.
    """

    tools = [
        list_balance_sheet_items_tool,
        get_balance_sheet_item_id_tool,
        get_fiscal_year_id_tool,
        get_amount_by_ids_tool,
        get_balance_tool,
        calculate_percentage_change_tool,
        format_as_percentage_tool,
        # Expose distractors as well
        get_total_debt_tool,
        calculate_debt_to_cash_ratio_tool,
        get_random_financial_quote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,            # safeguard against infinite loops
        verbosity_level=20,      # verbose logs useful for debugging
        return_full_result=True, # needed to capture messages & tool calls
    )
    return agent

###############################################################################
# Main CLI entry-point                                                        #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # smolagents Result object
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
