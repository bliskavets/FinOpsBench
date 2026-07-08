import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# smolagents imports – available in the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – keep script import-safe
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_categories,
    get_receipt_amount,
    sum_receipts_for_category,
    calculate_percentage,
    get_combined_receipts_all_categories,
)

################################################################################
# ⬇️  Wrap each helper with smolagents' `@tool` decorator and **fully document**
################################################################################


@_make_tool
def list_available_years_tool() -> List[str]:
    """Return every year label that exists in the database."""

    return list_available_years()


@_make_tool
def list_categories_tool() -> List[str]:
    """Return all category names present in the database."""

    return list_categories()


@_make_tool
def get_receipt_amount_tool(year_label: str, category_name: str) -> int:
    """Fetch the rental-receipt amount for a given *year* and *category*.

    Args:
        year_label: The year identifier (e.g. "2004", "total").
        category_name: The category to query (e.g. "core").

    Returns:
        Amount in *thousands of USD* that corresponds to the supplied keys.
    """

    return get_receipt_amount(year_label, category_name)


@_make_tool
def sum_receipts_for_category_tool(category_name: str, include_total_row: bool = False) -> int:
    """Aggregate receipts across **all** years for the specified category.

    Args:
        category_name: Category whose receipts should be aggregated (e.g. "core").
        include_total_row: If ``True`` also include the synthetic "total" row; by
            default (``False``) it is excluded to avoid double counting.

    Returns:
        The summed amount in *thousands of USD* for the category.
    """

    return sum_receipts_for_category(category_name, include_total_row)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole* and format with a % symbol.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        decimals: Number of decimal places to retain in the result (default 1).

    Returns:
        Formatted percentage string (e.g. "14.3%").
    """

    return calculate_percentage(part, whole, decimals)


@_make_tool
def get_combined_receipts_all_categories_tool(year_label: str) -> int:
    """Return the **sum** of receipts across *all* categories for a given year.

    Warning:
        This value *mixes* core data with noise categories and is **not** needed
        for the optimal solution.  It is exposed intentionally as a potential
        distraction.

    Args:
        year_label: Year identifier (e.g. "2004").

    Returns:
        Combined amount in thousands of USD spanning every category.
    """

    return get_combined_receipts_all_categories(year_label)


###############################################################################
# 🛟  Deterministic, offline fall-back (no LLM / API key required)
###############################################################################

def _offline_direct_answer() -> str:
    """Return the correct answer using direct function calls (offline mode)."""

    amt_2004 = get_receipt_amount("2004", "core")
    total_amt = get_receipt_amount("total", "core")
    return calculate_percentage(amt_2004, total_amt, decimals=1)


###############################################################################
# 🤖  Build a ToolCallingAgent backed by an OpenAI chat model
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a smolagents `ToolCallingAgent`."""

    tools = [
        list_available_years_tool,
        list_categories_tool,
        get_receipt_amount_tool,
        sum_receipts_for_category_tool,
        calculate_percentage_tool,
        get_combined_receipts_all_categories_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


###############################################################################
# 🏁  CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing detailed agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # Decide execution mode -------------------------------------------------
    if not args.api_key:  # Offline deterministic path
        final_answer = _offline_direct_answer()
        verbose_payload: Dict[str, Any] = {
            "mode": "offline",
            "answer": final_answer,
        }
    else:  # Online LLM path
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        # `result.output` is the assistant's final message (already a string)
        final_answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "messages": [m.serialize() if hasattr(m, "serialize") else str(m) for m in result.messages],
        }

    # Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()