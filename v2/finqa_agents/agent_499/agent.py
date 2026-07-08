import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions backed by the augmented SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_non_cash_categories,
    list_all_categories,
    get_expense_amount,
    get_total_operating_expense,
    sum_expenses_for_categories,
    compute_percentage,
    get_interest_expense,   # distractor
    describe_category,      # distractor
)

###############################################################################
# Tool wrappers exposed to the LLM agent
###############################################################################


@_make_tool
def list_non_cash_categories_tool() -> List[str]:
    """Return every expense category flagged as *non-cash* (e.g., depreciation).

    Returns:
        List[str]: A list of category names considered non-cash.
    """
    return list_non_cash_categories()


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return **all** defined expense category names (includes distractors).

    Returns:
        List[str]: Alphabetically sorted list of every category name in the DB.
    """
    return list_all_categories()


@_make_tool
def get_expense_amount_tool(category: str, year: int) -> float:
    """Fetch the dollar amount (in millions) for *category* in *year*.

    Args:
        category (str): Expense category (case-insensitive), e.g. "depreciation".
        year (int): Fiscal year, e.g. 2014.

    Returns:
        float: Amount in **millions** of USD for the given category and year.
    """
    return get_expense_amount(category, year)


@_make_tool
def get_total_operating_expense_tool(year: int) -> float:
    """Return total operating expenses (in millions) for *year*.

    Args:
        year (int): Fiscal year, e.g. 2014.

    Returns:
        float: Total operating expenses for the specified year (millions USD).
    """
    return get_total_operating_expense(year)


@_make_tool
def sum_expenses_for_categories_tool(categories: List[str], year: int) -> float:
    """Aggregate expenses for *categories* in *year* (millions of USD).

    Args:
        categories (List[str]): List of category names to sum.
        year (int): Fiscal year.

    Returns:
        float: Combined amount for the provided categories in the year (millions).
    """
    return sum_expenses_for_categories(categories, year)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator* as a percentage value.

    Args:
        numerator (float): Numerator of the fraction.
        denominator (float): Denominator of the fraction (must be non-zero).

    Returns:
        float: Percentage representation (e.g., 12.5 for 12.5 %).
    """
    return compute_percentage(numerator, denominator)


# ---------------------------- Distractor tools ---------------------------- #


@_make_tool
def get_interest_expense_tool(year: int) -> float:
    """Return *interest* expense for *year* (irrelevant to the main task).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Interest expense for the year (millions USD).
    """
    return get_interest_expense(year)


@_make_tool
def describe_category_tool(category: str) -> str:
    """Indicate whether *category* is cash or non-cash (informational only).

    Args:
        category (str): Expense category name.

    Returns:
        str: Text stating whether the category is cash or non-cash.
    """
    return describe_category(category)


# All tools exposed to the agent
TOOLS = [
    list_non_cash_categories_tool,
    list_all_categories_tool,
    get_expense_amount_tool,
    get_total_operating_expense_tool,
    sum_expenses_for_categories_tool,
    compute_percentage_tool,
    get_interest_expense_tool,   # distractor
    describe_category_tool,      # distractor
]

# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance-domain tools.

    Args:
        model_name (str): Chat model name (OpenAI-style).
        api_key (Optional[str]): OpenAI API key if required.
        api_base (Optional[str]): Custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance ready for use.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood
    """Run the tool-enabled agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
