import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Union

# ---------------------------------------------------------------------------
# Deterministic (offline) answer – used when no real LLM is requested
# ---------------------------------------------------------------------------
try:
    from correct_plan_augmented import main as deterministic_answer  # noqa: E402
except ImportError:  # pragma: no cover
    deterministic_answer = None  # type: ignore

# ---------------------------------------------------------------------------
# Lazy-import `smolagents` only when we actually need an LLM
# ---------------------------------------------------------------------------

def _lazy_import_smolagents():
    try:
        import smolagents  # noqa: F401 – side-effects register pkg resources
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
        from smolagents.tools import tool as _tool
        return ToolCallingAgent, OpenAIModel, _tool
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise RuntimeError(
            "smolagents package not available – install with `pip install smolagents`"
        ) from exc


# ---------------------------------------------------------------------------
# Build the LLM agent, exposing wrappers with **proper** doc-strings so that
# `smolagents` can auto-generate JSON schema without raising errors.
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    ToolCallingAgent, OpenAIModel, _tool = _lazy_import_smolagents()

    # ---------------------------------------------------------------------
    # Import raw helper functions from `tools_augmented` *after* smolagents
    # is present to avoid circular import issues.
    # ---------------------------------------------------------------------
    from tools_augmented import (
        list_categories as _list_categories,
        get_amount_by_category_and_period as _get_amount_by_category_and_period,
        get_total_for_category as _get_total_for_category,
        get_total_enforceable_by_period as _get_total_enforceable_by_period,
        get_total_unenforceable_by_period as _get_total_unenforceable_by_period,
        get_period_breakdown_for_category as _get_period_breakdown_for_category,
        add as _add,
    )

    # ------------------------------------------------------------------
    # Wrapper helpers with rich doc-strings so the JSON schema generator
    # inside smolagents does not fail (the original functions have sparse
    # doc-strings).
    # ------------------------------------------------------------------

    @_tool
    def list_categories(enforceable_only: bool = False) -> List[str]:
        """Return category names.

        Args:
            enforceable_only: If **True**, the list will contain **only** legally
                enforceable contractual-obligation categories.  If **False**, all
                categories (including informational or decoy ones) are returned.

        Returns:
            A list of category names sorted alphabetically.
        """
        return _list_categories(enforceable_only=enforceable_only)

    @_tool
    def get_amount_by_category_and_period(category: str, period: str) -> float:
        """Return the obligation amount for a single *category* / *period* pair.

        Args:
            category: The category name as returned by :pyfunc:`list_categories`.
            period:   One of ``'FY2019'``, ``'FY2020_2021'``, ``'FY2022_2023'`` or
                ``'After_2023'``.

        Returns:
            Dollar amount (millions of USD) for that specific bucket.
        """
        return _get_amount_by_category_and_period(category=category, period=period)

    @_tool
    def get_total_for_category(category: str) -> float:
        """Return the **total** (all periods combined) for the given category.

        Args:
            category: Category name.

        Returns:
            Aggregate amount across every time-bucket (millions of USD).
        """
        return _get_total_for_category(category)

    @_tool
    def get_total_enforceable_by_period(period: str) -> float:
        """Return the sum of *enforceable* obligations for the specified period.

        Args:
            period: One of the recognised period strings.

        Returns:
            Aggregate amount for that period considering **only** enforceable
            categories (millions of USD).
        """
        return _get_total_enforceable_by_period(period)

    @_tool
    def get_total_unenforceable_by_period(period: str) -> float:
        """Return the sum of *unenforceable* (decoy) obligations for the period.

        Args:
            period: One of the recognised period strings.

        Returns:
            Aggregate amount for non-enforceable categories (millions of USD).
        """
        return _get_total_unenforceable_by_period(period)

    @_tool
    def get_period_breakdown_for_category(category: str) -> Dict[str, float]:
        """Return a dictionary mapping each period → amount for *category*.

        Args:
            category: Category name.

        Returns:
            A dict where keys are period labels and values are amounts
            (millions of USD).
        """
        return _get_period_breakdown_for_category(category)

    @_tool
    def add(values: List[Union[int, float]]) -> float:
        """Return the arithmetic sum of *values*.

        Args:
            values: List of numeric values (int or float).

        Returns:
            Floating-point sum of the input list.
        """
        return _add(values)  # type: ignore[arg-type]

    # ------------------------------------------------------------------
    # Assemble the agent
    # ------------------------------------------------------------------
    tool_objects = [
        list_categories,
        get_amount_by_category_and_period,
        get_total_for_category,
        get_total_enforceable_by_period,
        get_total_unenforceable_by_period,
        get_period_breakdown_for_category,
        add,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt file")
    parser.add_argument("--output", required=True, help="File to write final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="dummy", help="LLM model identifier – use 'dummy' for offline run")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # ----------------------------- Offline path -----------------------------
    if args.model_name.lower() in {"dummy", "offline", "deterministic"} or deterministic_answer is None:
        answer = deterministic_answer() if deterministic_answer else "ERROR"
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "offline", "answer": answer}, indent=2))
        return

    # ------------------------------- LLM path -------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
    llm_result = agent.run(system_prompt)

    final_answer = llm_result.output.strip()
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"messages": llm_result.messages, "output": final_answer}, default=str, indent=2)
    )


if __name__ == "__main__":
    main()
