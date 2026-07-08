import argparse
import json
from pathlib import Path
from typing import Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation env must provide it
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from tools_augmented.py
# ---------------------------------------------------------------------------
import tools_augmented  # guaranteed to be on PYTHONPATH by the harness

###############################################################################
# We wrap EACH public helper we actually need with a fresh function that has a
# well-formed docstring so that *smolagents* can auto-generate the JSON schema.
###############################################################################

@_make_tool
def list_all_years_tool() -> list[int]:
    """Return a list of all fiscal years present in the database."""

    return tools_augmented.list_all_years()


@_make_tool
def find_latest_year_tool(years: list[int]) -> int:
    """Return the maximum (latest) fiscal year from *years*.

    Args:
        years: A list of integer years (e.g., ``[2013, 2014, 2015]``).

    Returns:
        The latest year in the list (e.g., ``2015``).
    """

    return tools_augmented.find_latest_year(years)


@_make_tool
def has_expense_tool(year: int, category_name: str) -> bool:
    """Check whether an expense entry exists for the given year & category.

    Args:
        year: Fiscal year (e.g., ``2015``).
        category_name: Expense category such as ``"legal expense"`` or
            ``"fdic expense"``.

    Returns:
        ``True`` if a corresponding row exists, otherwise ``False``.
    """

    return tools_augmented.has_expense(year, category_name)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar year into its surrogate key used by the DB.

    Args:
        year: Fiscal year (e.g., ``2015``).

    Returns:
        Surrogate key (integer) for the ``dim_year`` table.
    """

    return tools_augmented.get_year_id(year)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a category name into its surrogate key.

    Args:
        category_name: Case-insensitive category name (e.g., ``"fdic expense"``).

    Returns:
        Surrogate key (integer) for the ``dim_category`` table.
    """

    return tools_augmented.get_category_id(category_name)


@_make_tool
def get_expense_amount_by_ids_tool(year_id: int, category_id: int) -> float:
    """Return the expense amount (in millions USD) for the supplied IDs.

    Args:
        year_id: Surrogate key from ``dim_year``.
        category_id: Surrogate key from ``dim_category``.

    Returns:
        Expense amount expressed in millions of USD.
    """

    return tools_augmented.get_expense_amount_by_ids(year_id, category_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> str:
    """Return *part* as a percent of *whole* rounded to one decimal place.

    Args:
        part: Numerator.
        whole: Denominator (must be non-zero).

    Returns:
        Percentage string suffixed with ``"%"`` (e.g., ``"41.3%"``).
    """

    return tools_augmented.calculate_percentage(part, whole)

###############################################################################
# Build the ToolCallingAgent instance
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a smolagents ToolCallingAgent wired to our wrappers."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    wrapped_tools = [
        list_all_years_tool,
        find_latest_year_tool,
        has_expense_tool,
        get_year_id_tool,
        get_category_id_tool,
        get_expense_amount_by_ids_tool,
        calculate_percentage_tool,
    ]

    agent = ToolCallingAgent(
        tools=wrapped_tools,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent


###############################################################################
# Command-line entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for chosen model")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()
    verbose_payload: Any = {
        "output": final_answer,
        "messages": [str(m) for m in getattr(result, "messages", [])],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
