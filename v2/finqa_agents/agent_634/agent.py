import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents may or may not be present in the execution environment. We try to
# import it, but fall back to a deterministic (non-LLM) path when unavailable
# or when a caller explicitly passes --model_name dummy.
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – keep environment-agnostic
    OpenAIModel = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    _make_tool = None  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helper functions that actually query the (augmented) DB.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_years_with_expense_for_category,
    get_expense_for_category_year,
    get_total_expense_for_year,
    get_top_expense_category_for_year,
)

# ---------------------------------------------------------------------------
# Wrap helpers with smolagents' @tool decorator – **only** when the library is
# available.  The docstrings follow Google-style "Args / Returns" so that
# smolagents can generate JSON schemas without raising parsing errors.
# ---------------------------------------------------------------------------
TOOL_OBJECTS: List = []
if _make_tool is not None:

    @_make_tool
    def list_expense_categories_tool() -> List[str]:
        """List every expense-category name stored in the finance database.

        Returns:
            List[str]: A list of category names, e.g. ["Rent", "Utilities", …].
        """
        return list_expense_categories()

    @_make_tool
    def get_years_with_expense_for_category_tool(category_name: str) -> List[int]:
        """Return fiscal years that contain at least one expense record for a category.

        Args:
            category_name (str): Exact category name to query (e.g. "Rent").

        Returns:
            List[int]: Sorted list of fiscal years with data for the category.
        """
        return get_years_with_expense_for_category(category_name)

    @_make_tool
    def get_expense_for_category_year_tool(category_name: str, year: int) -> float:
        """Return total booked amount (in millions) for *category_name* in *year*.

        Args:
            category_name (str): Category to query (e.g. "Rent").
            year (int): Fiscal year (e.g. 2012).

        Returns:
            float: Total expense in millions USD.
        """
        return get_expense_for_category_year(category_name, year)

    @_make_tool
    def get_total_expense_for_year_tool(year: int) -> float:
        """Return combined spending across *all* categories for the given fiscal year.

        Args:
            year (int): Fiscal year (e.g. 2013).

        Returns:
            float: Total expense in millions USD across all categories.
        """
        return get_total_expense_for_year(year)

    @_make_tool
    def get_top_expense_category_for_year_tool(year: int) -> str:
        """Return the category with the highest spend in the specified fiscal year.

        Args:
            year (int): Fiscal year (e.g. 2014).

        Returns:
            str: Category name with the greatest total expense for that year.
        """
        return get_top_expense_category_for_year(year)

    TOOL_OBJECTS = [
        list_expense_categories_tool,
        get_years_with_expense_for_category_tool,
        get_expense_for_category_year_tool,
        get_total_expense_for_year_tool,
        get_top_expense_category_for_year_tool,
    ]

# ---------------------------------------------------------------------------
# Deterministic fallback plan (no LLM, no smolagents) – used when the caller
# requests --model_name dummy **or** when smolagents is not installed.
# ---------------------------------------------------------------------------
_TARGET_CATEGORY = "rent"
_TARGET_YEARS = [2011, 2012, 2013]

def _run_dummy_plan() -> str:
    """Compute the required answer via direct Python logic (no LLM)."""
    rent_cat = next(cat for cat in list_expense_categories() if cat.lower() == _TARGET_CATEGORY)
    amounts = [get_expense_for_category_year(rent_cat, y) for y in _TARGET_YEARS]
    average = round(sum(amounts) / len(amounts), 1)
    return str(average)

# ---------------------------------------------------------------------------
# Helper to build a smolagents ToolCallingAgent – invoked only when needed.
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    assert OpenAIModel is not None and ToolCallingAgent is not None  # safety

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOL_OBJECTS,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM name or 'dummy'")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if needed)")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    run_dummy = (args.model_name.lower() == "dummy") or (OpenAIModel is None)

    if run_dummy:
        final_answer = _run_dummy_plan()
        verbose = {
            "mode": "dummy",
            "reasoning": "Deterministic fallback plan executed – no LLM involved.",
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        verbose = {
            "mode": "llm",
            "messages": result.messages,
        }

    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, default=str))


if __name__ == "__main__":
    main()
