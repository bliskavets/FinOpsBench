import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool  # decorator that converts a Python
except ImportError as e:  # pragma: no cover – the eval harness must supply smolagents
    raise ImportError("The 'smolagents' package is required. Install it with `pip install smolagents`."
                      ) from e

# ---------------------------------------------------------------------------
# Domain-specific business-logic imported from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_investment_categories as _list_all_investment_categories,
    list_liquid_categories as _list_liquid_categories,
    list_non_liquid_categories as _list_non_liquid_categories,
    get_investment_amount as _get_investment_amount,
    get_tangible_book_value as _get_tangible_book_value,
    get_balance_sheet_item as _get_balance_sheet_item,
    sum_investment_categories as _sum_investment_categories,
    calculate_percentage as _calculate_percentage,
)

###############################################################################
#  Wrap every underlying function with an explicit docstring that *includes*
#  parameter descriptions – this is mandatory for the smolagents JSON-schema
#  generation that powers function-calling.
###############################################################################


@_tool
def list_all_investment_categories_tool() -> List[str]:
    """Return every distinct investment holding *category* in the database.

    Returns:
        A list of strings such as ["cash_equivalents", "private_equity", ...].
    """

    return _list_all_investment_categories()


@_tool
def list_liquid_categories_tool() -> List[str]:
    """Return investment holding categories that are flagged as *liquid*.

    Returns:
        List of category names whose ``is_liquid`` attribute equals 1.
    """

    return _list_liquid_categories()


@_tool
def list_non_liquid_categories_tool() -> List[str]:
    """Return categories that are *not* considered liquid (``is_liquid = 0``).

    Returns:
        List of non-liquid category names.
    """

    return _list_non_liquid_categories()


@_tool
def get_investment_amount_tool(period_date: str, category: str) -> float:
    """Return the amount (in billions USD) for a single investment category.

    Args:
        period_date: Reporting date in ISO format ``YYYY-MM-DD``.
        category: Investment holding category (e.g. ``"cash_equivalents"``).

    Returns:
        Numeric amount expressed in *billions* of USD.
    """

    return _get_investment_amount(period_date, category)


@_tool
def get_tangible_book_value_tool(period_date: str) -> float:
    """Return tangible book value for a specific reporting date.

    Args:
        period_date: Reporting date in ISO format ``YYYY-MM-DD``.

    Returns:
        Tangible book value (billions of USD).
    """

    return _get_tangible_book_value(period_date)


@_tool
def get_balance_sheet_item_tool(period_date: str, item: str) -> float:
    """Generic accessor for any balance-sheet item.

    Args:
        period_date: Reporting date in ISO format ``YYYY-MM-DD``.
        item: The balance-sheet field to retrieve (e.g. ``"total_assets"``).

    Returns:
        Amount (in billions USD) for the requested item/date.
    """

    return _get_balance_sheet_item(period_date, item)


@_tool
def sum_investment_categories_tool(period_date: str, categories: List[str]) -> float:
    """Return the combined amount for several investment categories.

    Args:
        period_date: Reporting date in ISO ``YYYY-MM-DD`` format.
        categories: List of category names to be summed.

    Returns:
        Total of the specified categories (billions USD).
    """

    return _sum_investment_categories(period_date, categories)


@_tool
def calculate_percentage_tool(part: float, whole: float) -> int:
    """Return ``round((part / whole) * 100)`` as an integer percentage.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator.

    Returns:
        Rounded integer percentage.
    """

    return _calculate_percentage(part, whole)


###############################################################################
# Utility: construct the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up to the finance-domain tools.

    Args:
        model_name: OpenAI (or compatible) model name, e.g. ``"gpt-3.5-turbo"``.
        api_key: API key for the model provider.
        api_base: Optional custom base URL for the API endpoint.

    Returns:
        Configured ``ToolCallingAgent`` ready to run.
    """

    tool_objects = [
        list_all_investment_categories_tool,
        list_liquid_categories_tool,
        list_non_liquid_categories_tool,
        get_investment_amount_tool,
        get_tangible_book_value_tool,
        get_balance_sheet_item_tool,
        sum_investment_categories_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # avoid infinite loops but leave room for thinking
        verbosity_level=20,    # include detailed traces for debugging
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance QA agent with tool-calling abilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to save the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="Model API key (env var fallback)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    # Save a verbose trace for debugging / grading
    verbose_payload = {
        "final_answer": result.output,
        # tool messages are Pydantic objects; convert to dict where possible
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
