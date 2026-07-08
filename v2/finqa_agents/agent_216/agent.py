import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific business-logic lives in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_liquidity_categories,
    get_liquidity_amount_for_year_and_category,
    compute_sum,
    calculate_percent_change,
)

###############################################################################
#  OFF-LINE deterministic path (no LLM, no network required)                 #
###############################################################################

def _aggregate_liquidity(year: int) -> float:
    """Return the *total* liquidity for the requested fiscal year.

    Args:
        year: Fiscal year (e.g. 2006)

    Returns:
        The sum (in millions of USD) of all liquidity components that exist
        for the given year.
    """
    cats: List[str] = list_liquidity_categories(year)
    amounts = [get_liquidity_amount_for_year_and_category(year, c) for c in cats]
    return compute_sum(amounts)


def _offline_compute_answer() -> str:
    """Deterministically compute the percent change between 2005 and 2006."""
    total_2005 = _aggregate_liquidity(2005)
    total_2006 = _aggregate_liquidity(2006)
    return calculate_percent_change(total_2006, total_2005, decimals=1)

###############################################################################
#  LLM / tool-calling path (uses smolagents)                                  #
###############################################################################

def _run_llm_agent(
    system_prompt: str,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> str:
    """Invoke a *smolagents* ToolCallingAgent to answer the question."""

    try:
        from smolagents import ToolCallingAgent  # type: ignore
        from smolagents.tools import tool as _make_tool  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
    except ImportError as exc:  # pragma: no cover – evaluation env expected to have smolagents
        raise ImportError(
            "The 'smolagents' package is required for live LLM execution.\n"
            "Install it via `pip install smolagents`."
        ) from exc

    # ------------------------------------------------------------------
    #   Wrap Python functions as smolagents tools **WITH PROPER DOCSTRINGS**
    # ------------------------------------------------------------------

    @_make_tool
    def list_liquidity_categories_tool(year: int) -> List[str]:
        """Return liquidity component names for a fiscal year.

        Args:
            year: Fiscal year (e.g. 2006).

        Returns:
            A list of category strings such as ``[\"cash\", \"cash_equivalents\"]``.
        """
        return list_liquidity_categories(year)

    @_make_tool
    def get_liquidity_amount_for_year_and_category_tool(year: int, category: str) -> float:
        """Return the amount of a specific liquidity category for a year.

        Args:
            year: Fiscal year (e.g. 2005).
            category: Liquidity category name (e.g. ``"cash"``).

        Returns:
            Amount in millions of USD for the requested category and year.
        """
        return get_liquidity_amount_for_year_and_category(year, category)

    @_make_tool
    def compute_sum_tool(values: List[float]) -> float:
        """Return the arithmetic sum of numeric values provided.

        Args:
            values: A list of numbers to add together.

        Returns:
            The sum of *values* as a float.
        """
        return compute_sum(values)

    @_make_tool
    def calculate_percent_change_tool(new_value: float, old_value: float, decimals: int = 1) -> str:
        """Compute the percent change from *old_value* to *new_value*.

        Args:
            new_value: The later value.
            old_value: The earlier value.
            decimals: Number of decimal places to include in the formatted result.

        Returns:
            A string such as ``"86.9%"``.
        """
        return calculate_percent_change(new_value, old_value, decimals)

    # Assemble tool list --------------------------------------------------
    tools = [
        list_liquidity_categories_tool,
        get_liquidity_amount_for_year_and_category_tool,
        compute_sum_tool,
        calculate_percent_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=False,
    )

    return agent.run(system_prompt)

###############################################################################
#  CLI entry-point                                                           #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Run the QA agent (offline or LLM mode).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for debug info & reasoning")
    parser.add_argument("--model_name", default="offline", help="LLM id; use 'offline' for deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the provider")
    args = parser.parse_args()

    # Read system prompt (even if unused in offline mode)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    verbose: dict = {
        "mode": None,
        "answer": None,
    }

    if args.model_name.lower() == "offline":
        verbose["mode"] = "offline"
        answer = _offline_compute_answer()
    else:
        verbose["mode"] = "llm"
        answer = _run_llm_agent(system_prompt, args.model_name, args.api_key, args.api_base)

    # Persist outputs -----------------------------------------------------
    Path(args.output).write_text(answer.strip(), encoding="utf-8")
    verbose["answer"] = answer.strip()
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
