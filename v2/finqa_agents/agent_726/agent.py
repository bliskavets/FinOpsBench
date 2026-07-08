import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra will have it
    raise ImportError(
        "The 'smolagents' package is required to run agent.py.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives imported from tools_augmented.py
# ---------------------------------------------------------------------------
import tools_augmented as _t

###############################################################################
#                           WRAPPER FUNCTIONS (TOOLS)                        #
# Each wrapper exposes *only* the parameters that are relevant to the agent  #
# and provides a well-structured docstring so that smolagents can derive the #
# JSON schema without complaining about undocumented arguments such as       #
# `db_path`.                                                                 #
###############################################################################

@_make_tool
def list_departments_tool() -> List[str]:
    """Return the names of all departments available in the cost database.
    Returns:
        A list of department names ordered alphabetically.
    """
    return _t.list_departments()


@_make_tool
def get_department_id_tool(name: str) -> int:
    """Translate a department *name* into its internal identifier.

    Args:
        name: The exact department name as returned by `list_departments_tool`.
    Returns:
        The integer primary-key ID for that department.
    """
    return _t.get_department_id(name)


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return all expense category labels present in the database.

    Returns:
        A list of human-readable category names (e.g., "Total", "Travel").
    """
    return _t.list_expense_categories()


@_make_tool
def get_category_id_tool(category: str) -> int:
    """Translate a category label into its internal identifier.

    Args:
        category: The category label exactly as returned by
                   `list_expense_categories_tool`.
    Returns:
        The integer primary-key ID for that category.
    """
    return _t.get_category_id(category)


@_make_tool
def list_years_with_expense_tool(department_id: int, category_id: int) -> List[int]:
    """List fiscal years for which expense data exists for a given department
    and category.

    Args:
        department_id: Internal ID for the department.
        category_id:   Internal ID for the expense category.
    Returns:
        Sorted list of fiscal years (integers).
    """
    return _t.list_years_with_expense(department_id, category_id)


@_make_tool
def fetch_quarterly_expense_tool(year: int, quarter: int, department_id: int, category_id: int) -> float:
    """Fetch the expense amount for a single quarter.

    Args:
        year:          Fiscal year (e.g., 2013).
        quarter:       Quarter number (1-4).
        department_id: Department identifier.
        category_id:   Expense-category identifier.
    Returns:
        Expense amount in *millions* of USD.
    """
    return _t.fetch_quarterly_expense(year, quarter, department_id, category_id)


@_make_tool
def sum_expense_for_year_tool(year: int, department_id: int, category_id: int) -> float:
    """Aggregate the four quarterly expense figures into a yearly total.

    Args:
        year:          Fiscal year (e.g., 2012).
        department_id: Department identifier.
        category_id:   Expense-category identifier.
    Returns:
        Year-total expense in millions of USD.
    """
    return _t.sum_expense_for_year(year, department_id, category_id)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute the percentage change between two numeric amounts.

    Args:
        old_value: Baseline value.
        new_value: New value.
    Returns:
        Percentage change formatted with one decimal followed by a percent sign
        (e.g., "-18.3%", "5.0%").
    """
    return _t.compute_percentage_change(old_value, new_value)


# ----------------------------  Supplementary tools -------------------------

@_make_tool
def list_quarters_tool() -> List[int]:
    """Return a list of valid quarter numbers (1-4).  Mostly for completeness."""
    return _t.list_quarters()


@_make_tool
def fetch_department_total_all_years_tool(department_name: str) -> Dict[int, float]:
    """Return the yearly *total* expenses for the specified department.

    Args:
        department_name: Exact department name (case sensitive).
    Returns:
        Mapping of fiscal year → total expense (millions of USD).
    """
    return _t.fetch_department_total_all_years(department_name)

# ---------------------------------------------------------------------------
# Helper to instantiate the LLM-backed agent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to our wrapper tools."""

    tool_objects = [
        list_departments_tool,
        get_department_id_tool,
        list_expense_categories_tool,
        get_category_id_tool,
        list_years_with_expense_tool,
        fetch_quarterly_expense_tool,
        sum_expense_for_year_tool,
        compute_percentage_change_tool,
        # extra / decoy
        list_quarters_tool,
        fetch_department_total_all_years_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,         # generous exploration budget
        verbosity_level=20,   # include tool traces in verbose payload
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple runner
    parser = argparse.ArgumentParser(description="Run the finance QA tool-calling agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="Path where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
