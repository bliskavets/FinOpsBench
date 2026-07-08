import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# -----------------------------------------------------------------------------
# Ensure the augmented SQLite DB exists BEFORE any tool is invoked
# -----------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_augmented_db
from tools_augmented import _DB_PATH  # expected DB location for the tool layer


def _ensure_database() -> None:
    """Create / re-create the augmented database if it is missing or empty."""
    if (not _DB_PATH.exists()) or (_DB_PATH.stat().st_size < 1024):
        _DB_PATH.unlink(missing_ok=True)  # start from a clean slate
        build_augmented_db(str(_DB_PATH))


# -----------------------------------------------------------------------------
# smolagents – light-weight wrapper around OpenAI-compatible chat models
# -----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by the evaluation env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc


# -----------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# -----------------------------------------------------------------------------
from tools_augmented import (
    calculate_percentage,
    compute_difference,
    get_all_quarterly_expenses,
    get_average_quarterly_expense,
    get_quarterly_expense,
    get_yearly_expense,
    list_all_categories,
    list_categories_above_threshold,
    list_years_for_category,
)

###############################################################################
#                      Thin wrappers to expose each tool                      #
###############################################################################


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> float:
    """Return what percentage *part* represents of *whole*.

    Args:
        part: The numerator in the percentage calculation.
        whole: The denominator in the percentage calculation.

    Returns:
        The percentage value (e.g., 8.6 for 8.6%).
    """
    return calculate_percentage(part, whole)


@_make_tool
def compute_difference_tool(new_value: float, old_value: float) -> float:
    """Compute a simple difference *new_value − old_value*.

    Args:
        new_value: The more recent / larger value.
        old_value: The older / baseline value.

    Returns:
        The arithmetic difference (can be negative).
    """
    return compute_difference(new_value, old_value)


@_make_tool
def get_all_quarterly_expenses_tool(category: str, year: int) -> Dict[int, float]:
    """Return a mapping {quarter → amount} for the four quarters of *year*.

    Args:
        category: Expense category name (e.g., "fuel").
        year: Fiscal year (e.g., 2012).

    Returns:
        Dictionary keyed by quarter number (1-4) with amounts in millions.
    """
    return get_all_quarterly_expenses(category, year)


@_make_tool
def get_average_quarterly_expense_tool(category: str, year: int) -> float:
    """Return the average of the four quarterly expenses.

    Args:
        category: Expense category name.
        year: Fiscal year.

    Returns:
        Average quarterly expense (millions).
    """
    return get_average_quarterly_expense(category, year)


@_make_tool
def get_quarterly_expense_tool(category: str, year: int, quarter: int) -> float:
    """Return the expense for a single quarter.

    Args:
        category: Expense category name.
        year: Fiscal year.
        quarter: Quarter number (1-4).

    Returns:
        Expense amount for the specified quarter (millions).
    """
    return get_quarterly_expense(category, year, quarter)


@_make_tool
def get_yearly_expense_tool(category: str, year: int) -> float:
    """Return the annual total expense for *category* and *year*.

    Args:
        category: Expense category name.
        year: Fiscal year.

    Returns:
        Annual total (millions).
    """
    return get_yearly_expense(category, year)


@_make_tool
def list_all_categories_tool() -> List[str]:
    """List every expense category present in the ledger.

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_all_categories()


@_make_tool
def list_categories_above_threshold_tool(year: int, threshold: float) -> List[str]:
    """Return categories whose *yearly* total exceeds *threshold* (in millions).

    Args:
        year: Fiscal year.
        threshold: Threshold in millions of USD.

    Returns:
        List of category names.
    """
    return list_categories_above_threshold(year, threshold)


@_make_tool
def list_years_for_category_tool(category: str) -> List[int]:
    """Return all fiscal years for which data exist for *category*.

    Args:
        category: Expense category name.

    Returns:
        Sorted list of years available for that category.
    """
    return list_years_for_category(category)


###############################################################################
#                        Helper – build the ToolCallingAgent                  #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a smolagents *ToolCallingAgent*."""

    tool_objs = [
        calculate_percentage_tool,
        compute_difference_tool,
        get_all_quarterly_expenses_tool,
        get_average_quarterly_expense_tool,
        get_quarterly_expense_tool,
        get_yearly_expense_tool,
        list_all_categories_tool,
        list_categories_above_threshold_tool,
        list_years_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,          # enough for multi-hop reasoning
        verbosity_level=20,    # include tool usage in the trace
        return_full_result=True,
    )


###############################################################################
#                                CLI entry-point                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the agent with the provided system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-expense agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (overrides env var if set)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL")
    args = parser.parse_args()

    # 1️⃣  Ensure database is ready
    _ensure_database()

    # 2️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # 3️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 4️⃣  Persist plain answer
    Path(args.output).write_text(final_answer)

    # 5️⃣  Persist verbose reasoning trace – ensure JSON serialisable
    try:
        json.dumps(agent_result.messages)  # will succeed if already serialisable
        messages_payload: Any = agent_result.messages
    except TypeError:
        # Fallback: convert each message to string representation
        messages_payload = [str(m) for m in agent_result.messages]

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": messages_payload,
    }

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
