import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents – LLM & Tool wrappers
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided inside eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_liability_categories,
    list_expense_categories,
    list_liability_years,
    get_liability_amount,
    get_expense_amount,
    compute_percentage_decrease,
)

###############################################################################
# 1️⃣  Thin wrappers that expose each helper as a *tool* to the agent         #
###############################################################################


@_make_tool
def list_liability_categories_tool() -> List[str]:
    """List every liability category stored in the finance database.

    Returns:
        List[str]: Alphabetically-sorted human-readable category names.
    """

    return list_liability_categories()


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return the names of categories containing *expense* figures.

    Although most categories overlap with the liability list, agents should
    not assume a one-to-one correspondence.

    Returns:
        List[str]: Sorted list of category names that have expense data.
    """

    return list_expense_categories()


@_make_tool
def list_liability_years_tool(category_name: str) -> List[int]:
    """List fiscal years holding *liability* data for a given category.

    Args:
        category_name (str): Human-readable liability category name as
            returned by ``list_liability_categories_tool``.

    Returns:
        List[int]: Sorted list of years for which liability amounts exist.
    """

    return list_liability_years(category_name)


@_make_tool
def get_liability_amount_tool(category_name: str, year: int) -> float:
    """Fetch a liability amount (in millions of USD) for a given year.

    Args:
        category_name (str): Liability category to query.
        year (int): Fiscal year (e.g. 2018).

    Returns:
        float: Liability amount expressed in millions.
    """

    return get_liability_amount(category_name, year)


@_make_tool
def get_expense_amount_tool(category_name: str, year: int) -> float:
    """Fetch an *expense* amount (in millions of USD) for a given year.

    This is a distractor tool – it is *not* required for the optimal plan.

    Args:
        category_name (str): Expense category to query.
        year (int): Fiscal year.

    Returns:
        float: Expense amount expressed in millions.
    """

    return get_expense_amount(category_name, year)


@_make_tool
def compute_percentage_decrease_tool(previous_value: float, current_value: float, decimals: int = 2) -> str:
    """Compute the percentage decrease from *previous_value* to *current_value*.

    Args:
        previous_value (float): Baseline amount.
        current_value (float): Newer amount against which the baseline is
            compared.
        decimals (int, optional): Number of decimal places in the formatted
            percentage (default is 2).

    Returns:
        str: Formatted percentage decrease, e.g. ``"7.97%"``.
    """

    return compute_percentage_decrease(previous_value, current_value, decimals)


###############################################################################
# 2️⃣  Deterministic (offline) path – used when no API key is supplied       #
###############################################################################

def _deterministic_answer() -> str:
    """Return the ground-truth answer without invoking an LLM."""

    # Identify the target liability category
    target_category = next(
        c for c in list_liability_categories() if "Deferred Compensation" in c
    )

    # Obtain 2017 & 2018 liability amounts
    amt_2017 = get_liability_amount(target_category, 2017)
    amt_2018 = get_liability_amount(target_category, 2018)

    # Compute percentage decrease
    return compute_percentage_decrease(amt_2017, amt_2018, decimals=2)


###############################################################################
# 3️⃣  Build the LLM-powered agent (only when credentials are provided)      #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the domain toolset."""

    tools = [
        list_liability_categories_tool,
        list_expense_categories_tool,
        list_liability_years_tool,
        get_liability_amount_tool,
        get_expense_amount_tool,
        compute_percentage_decrease_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# 4️⃣  Command-line entry-point                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the QA agent and persist outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – offline mode if missing)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # Choose execution mode
    use_llm = bool(args.api_key or os.environ.get("OPENAI_API_KEY"))

    if use_llm:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        final_answer = agent_result.output.strip()
        verbose_payload = {
            "output": agent_result.output,
            "messages": [str(m) for m in agent_result.messages],
        }
    else:
        final_answer = _deterministic_answer()
        verbose_payload = {
            "output": final_answer,
            "path": "offline-deterministic",
        }

    # Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


###############################################################################
# 5️⃣  Helper for test_agent.py                                              #
###############################################################################

def calculate_answer_offline() -> str:
    """Expose the deterministic computation for external tests."""

    return _deterministic_answer()


if __name__ == "__main__":
    main()
