import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool  # decorator used to expose a tool
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_category_id,
    list_available_years,
    get_yearly_expense,
    get_operating_lease_expense,
    calculate_percentage_change,
    get_random_expense,
    sum_expenses_for_year,
)

###############################################################################
# Thin wrappers that expose our helpers as *smolagents* tools                 #
###############################################################################


@_tool
def list_expense_categories_tool() -> List[str]:
    """Return the names of all expense categories stored in the database."""
    return list_expense_categories()


@_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal numeric id for an expense category.

    Args:
        category_name: The (case-insensitive) name of the expense category,
            e.g. "operating_lease_rental".

    Returns:
        The integer `category_id` corresponding to the supplied category name.
    """
    return get_category_id(category_name)


@_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of all fiscal years present in the dataset."""
    return list_available_years()


@_tool
def get_yearly_expense_tool(year: int, category_id: int) -> float:
    """Return the expense amount (in millions USD) for a year & category.

    Args:
        year: Fiscal year (e.g., 2008).
        category_id: Numeric id of the expense category.

    Returns:
        Expense amount expressed in millions of USD.
    """
    return get_yearly_expense(year, category_id)


@_tool
def get_operating_lease_expense_tool(year: int) -> float:
    """Return the operating-lease rental expense for the given year.

    Args:
        year: Fiscal year for which to fetch the operating-lease rental expense.

    Returns:
        Expense amount (millions USD) for operating-lease rentals in `year`.
    """
    return get_operating_lease_expense(year)


@_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        old_value: The starting value.
        new_value: The ending value.

    Returns:
        Percentage change calculated as ((new − old) / old) × 100.
    """
    return calculate_percentage_change(old_value, new_value)


# ---------------------------- distraction tools ---------------------------- #


@_tool
def get_random_expense_tool(year: int) -> float:
    """Return a random expense amount for ANY category in the given year.

    Args:
        year: Fiscal year from which to sample a random expense.

    Returns:
        Randomly selected expense amount (millions USD).
    """
    return get_random_expense(year)


@_tool
def sum_expenses_for_year_tool(year: int) -> float:
    """Return the sum of *all* expense categories for a fiscal year.

    Args:
        year: Fiscal year whose total expenses should be summed.

    Returns:
        Total expenses for the year (millions USD).
    """
    return sum_expenses_for_year(year)

###############################################################################
# Agent builder                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to the wrapped tools."""

    tool_objects = [
        list_expense_categories_tool,
        get_category_id_tool,
        list_available_years_tool,
        get_yearly_expense_tool,
        get_operating_lease_expense_tool,
        calculate_percentage_change_tool,
        # distraction tools
        get_random_expense_tool,
        sum_expenses_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=2,
        return_full_result=True,
    )
    return agent

###############################################################################
# Main CLI entry-point                                                        #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-enabled LLM agent on the finance scenario.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 3️⃣  Serialise messages/tool calls for debugging
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()