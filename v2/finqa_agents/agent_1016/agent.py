import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents (light-weight agentic framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required.  Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic (wrapped in tools) – comes from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_departments,
    get_department_name,
    find_department_codes_by_keyword,
    list_expense_categories,
    get_category_name,
    find_category_codes_by_keyword,
    get_expense_amount,
    calculate_percentage_change,
    format_percentage,
    get_total_expense_for_year,
    get_average_expense_by_category,
)

################################################################################
# 🛠  Thin wrappers that expose the Python callables as *smolagents* tools
#     Every docstring includes explicit **Args** / **Returns** sections so that
#     smolagents can derive a JSON schema without raising parsing errors.
################################################################################

@_make_tool
def list_departments_tool() -> List[str]:
    """Return every department code available in the dataset.

    Args:
        None
    Returns:
        List[str]: A list of department codes such as ["RD", "MKT", ...].
    """
    return list_departments()


@_make_tool
def get_department_name_tool(dept_code: str) -> str:
    """Return the human-readable department *name* for the given code.

    Args:
        dept_code (str): Department code (e.g., "RD").
    Returns:
        str: The long name (e.g., "Research & Development").
    """
    return get_department_name(dept_code)


@_make_tool
def find_department_codes_by_keyword_tool(keyword: str) -> List[str]:
    """Fuzzy-search department names that contain *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to search for in department names.
    Returns:
        List[str]: Matching department codes sorted alphabetically.
    """
    return find_department_codes_by_keyword(keyword)


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return every expense *category* code in the dataset.

    Args:
        None
    Returns:
        List[str]: A list like ["RESEARCH", "CAPEX", ...].
    """
    return list_expense_categories()


@_make_tool
def get_category_name_tool(cat_code: str) -> str:
    """Return the human-readable name for an expense category code.

    Args:
        cat_code (str): Category code (e.g., "RESEARCH").
    Returns:
        str: Long name of the category (e.g., "Research Expense").
    """
    return get_category_name(cat_code)


@_make_tool
def find_category_codes_by_keyword_tool(keyword: str) -> List[str]:
    """Fuzzy-search category names that contain *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to look for in category names.
    Returns:
        List[str]: Matching category codes sorted alphabetically.
    """
    return find_category_codes_by_keyword(keyword)


@_make_tool
def get_expense_amount_tool(year: int, dept_code: str, cat_code: str) -> float:
    """Return the expense (in millions) for the specified year/department/category.

    Args:
        year (int): Fiscal year (e.g., 2015).
        dept_code (str): Department code (e.g., "RD").
        cat_code (str): Category code (e.g., "RESEARCH").
    Returns:
        float: Expense amount expressed in millions of USD.
    """
    return get_expense_amount(year, dept_code, cat_code)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline value.
        new_value (float): New value to compare against the baseline.
    Returns:
        float: Percentage change (negative means decrease).
    """
    return calculate_percentage_change(old_value, new_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with a fixed number of decimals.

    Args:
        value (float): Value to format.
        decimals (int, optional): Number of decimal places. Defaults to 1.
    Returns:
        str: Formatted percentage string (e.g., "-1.0%").
    """
    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Distraction helpers – not needed for the optimal reasoning path
# ---------------------------------------------------------------------------

@_make_tool
def get_total_expense_for_year_tool(year: int) -> float:
    """Return the *total* company expense for the specified fiscal year.

    Args:
        year (int): Fiscal year.
    Returns:
        float: Total expense in millions.
    """
    return get_total_expense_for_year(year)


@_make_tool
def get_average_expense_by_category_tool(year: int, cat_code: str) -> float:
    """Average expense across all departments for a given category & year.

    Args:
        year (int): Fiscal year.
        cat_code (str): Expense category code.
    Returns:
        float: Average expense in millions.
    """
    return get_average_expense_by_category(year, cat_code)


# ---------------------------------------------------------------------------
# Utility to assemble the ToolCallingAgent wired with our wrappers
# ---------------------------------------------------------------------------

def _build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent with all registered tools."""

    tool_registry: List[Tool] = [
        # Core tools
        list_departments_tool,
        get_department_name_tool,
        find_department_codes_by_keyword_tool,
        list_expense_categories_tool,
        get_category_name_tool,
        find_category_codes_by_keyword_tool,
        get_expense_amount_tool,
        calculate_percentage_change_tool,
        format_percentage_tool,
        # Distraction tools (kept at the tail)
        get_total_expense_for_year_tool,
        get_average_expense_by_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to capture the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
