import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents – must be available inside the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Task-specific Python helpers coming from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_category_id,
    get_recent_years_for_category,
    get_yearly_expense,
    get_quarterly_expense,  # a decoy tool – still exposed
    calculate_average,
    round_to_nearest_25,
)

###############################################################################
#                                Tool wrappers                               #
###############################################################################
# Every helper is wrapped with `@tool` so that smolagents exposes it to the LLM
# together with the JSON schema that describes its arguments/return-type.
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return **all** distinct expense-category names in the database.

    Returns:
        A list of unique category names (e.g., ``["Advertising Costs", "Legal", ...]``).
    """
    return list_expense_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Map an *expense category* to its internal numeric id.

    Args:
        category_name: Exact name of the category as stored in the DB 
            (for example, ``"Advertising Costs"``).

    Returns:
        The primary-key integer that identifies the category inside the database.
    """
    return get_category_id(category_name)


@_make_tool
def get_recent_years_for_category_tool(category_name: str, limit: int = 3) -> List[int]:
    """Return the newest fiscal years that hold data for the chosen category.

    Args:
        category_name: Human-readable name of the expense category.
        limit: Maximum number of years to return (default **3**).

    Returns:
        A list of years sorted in *descending* order, e.g. ``[2015, 2014, 2013]``.
    """
    return get_recent_years_for_category(category_name, limit)


@_make_tool
def get_yearly_expense_tool(category_name: str, year: int) -> int:
    """Fetch the annual amount (in millions USD) for a category and year.

    Args:
        category_name: Expense category (e.g., ``"Advertising Costs"``).
        year: Fiscal year (e.g., ``2015``).

    Returns:
        Total spend for that category/year expressed in *millions of dollars*.
    """
    return get_yearly_expense(category_name, year)


# The following tool is *not* required for the optimal solution but is provided
# intentionally to add a possible distraction for the agent.


@_make_tool
def get_quarterly_expense_tool(year: int, quarter: int, category_name: str) -> int:
    """Retrieve the amount booked for a category in a specific quarter.

    Args:
        year: Fiscal year (e.g., 2014).
        quarter: Quarter number (**1**–**4**).
        category_name: Expense category.

    Returns:
        Quarterly spend in millions of USD.
    """
    return get_quarterly_expense(year, quarter, category_name)


@_make_tool
def calculate_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        values: List of numeric values.

    Returns:
        The average of the supplied numbers.
    """
    return calculate_average(values)


@_make_tool
def round_to_nearest_25_tool(value: float) -> int:
    """Round a number to the nearest multiple of 25 (millions).

    Args:
        value: Numeric value to round.

    Returns:
        The value rounded to the nearest 25 (e.g. 271 → 275).
    """
    return round_to_nearest_25(value)


###############################################################################
#                              Build the agent                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a `ToolCallingAgent` wired to the financial tools.

    Args:
        model_name: The chat-model identifier (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the model provider (if required).
        api_base:   Alternate base URL for OpenAI-compatible endpoints.

    Returns:
        An instance of ``ToolCallingAgent`` ready to reason with the tools.
    """

    tools = [
        list_expense_categories_tool,
        get_category_id_tool,
        get_recent_years_for_category_tool,
        get_yearly_expense_tool,
        get_quarterly_expense_tool,  # decoy
        calculate_average_tool,
        round_to_nearest_25_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # capture detailed reasoning for debugging
        return_full_result=True,
    )


###############################################################################
#                               CLI wrapper                                  #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for OpenAI-compatible endpoint")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialize the verbose run result in a version-agnostic way
    if hasattr(run_result, "model_dump"):
        verbose_data = run_result.model_dump()
    elif hasattr(run_result, "dict"):
        verbose_data = run_result.dict()
    else:
        # Fallback – capture the most important fields manually
        verbose_data = {
            "output": getattr(run_result, "output", ""),
            "steps": getattr(run_result, "steps", None),
        }

    Path(args.output_verbose).write_text(json.dumps(verbose_data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()