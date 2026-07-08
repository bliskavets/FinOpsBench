import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific primitives coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_between,
    list_active_division_ids,
    list_all_expense_categories,
    get_expense_category_id,
    get_expense_amount,
    compute_total_amount,
    get_total_expense_for_division_year,  # <- distractor, kept intentionally
)

###############################################################################
#   Wrap the primitives with the @tool decorator so that the LLM can call them
###############################################################################


@_tool
def list_years_between_tool(start_year: int, end_year: int) -> List[int]:
    """Return consecutive calendar years between two endpoints.

    Args:
        start_year: The first year in the interval (inclusive).
        end_year:   The last year in the interval (inclusive).

    Returns:
        A list of integer years from *start_year* to *end_year*.
    """
    return list_years_between(start_year, end_year)


@_tool
def list_active_division_ids_tool() -> List[int]:
    """Return identifiers of divisions that are currently *active* in the database.

    Returns:
        A list of integer division IDs whose *active* flag equals 1.
    """
    return list_active_division_ids()


@_tool
def list_all_expense_categories_tool() -> Dict[int, str]:
    """Return a mapping of every expense-category id to its name.

    Returns:
        A dictionary keyed by *category_id*; values are category names.
    """
    return list_all_expense_categories()


@_tool
def get_expense_category_id_tool(category_name: str) -> int:
    """Return the id corresponding to a given expense *category_name*.

    Args:
        category_name: Exact or case-insensitive name of the expense category
            (e.g., "Depreciation").

    Returns:
        The integer *category_id* for *category_name*.
    """
    return get_expense_category_id(category_name)


@_tool
def get_expense_amount_tool(division_id: int, category_id: int, year: int) -> int:
    """Return the expense amount for a (division, category, year) triple.

    Args:
        division_id: Identifier of the division.
        category_id: Identifier of the expense category.
        year:        Fiscal year (four-digit).

    Returns:
        Expense amount expressed in millions of USD.
    """
    return get_expense_amount(division_id, category_id, year)


@_tool
def compute_total_amount_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integers.

    Args:
        amounts: List of integer values to be summed.

    Returns:
        The sum of the supplied *amounts*.
    """
    return compute_total_amount(amounts)


@_tool
def get_total_expense_for_division_year_tool(division_id: int, year: int) -> int:
    """Return the *aggregate* (all-categories) expenses for a division/year.

    NOTE: This is a distractor and is **not** necessary for answering the target
    depreciation question.

    Args:
        division_id: Identifier of the division.
        year:        Fiscal year.

    Returns:
        Total expenses across *all* categories for the supplied (division, year).
    """
    return get_total_expense_for_division_year(division_id, year)


# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent wired to the above tool wrappers
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent ready for inference.

    Args:
        model_name: Identifier of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:    Provider API key, if required by the backend.
        api_base:   Optional custom base URL for the API provider.

    Returns:
        A configured ToolCallingAgent instance that can execute tool calls.
    """

    tool_objs: List[Tool] = [
        list_years_between_tool,
        list_active_division_ids_tool,
        list_all_expense_categories_tool,
        get_expense_category_id_tool,
        get_expense_amount_tool,
        compute_total_amount_tool,
        get_total_expense_for_division_year_tool,  # distractor exposed intentionally
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=15,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent on the supplied system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent on the depreciation question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the LLM.")
    parser.add_argument("--api_key", default=None, help="Provider API key (if required).")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API.")
    parser.add_argument("--output", required=True, help="File where the final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored.",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent: ToolCallingAgent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
