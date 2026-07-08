import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id_by_name,
    get_value_for_year_and_category,
    average_two_numbers,
    list_available_categories,
    get_interest_income,
    get_random_footnote,
)

# The evaluation environment is expected to provide *smolagents*
try:
    from smolagents.tools import tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError:  # pragma: no cover
    tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

# =============================================================================
# Fallback: deterministic, model-free computation ("offline" mode)
# =============================================================================

def _compute_answer_offline() -> str:
    """Return the correct numeric answer **without** invoking an LLM.

    This mirrors *correct_plan_augmented.py* so the agent can be executed even
    when an LLM or Internet access is unavailable.
    """
    cat_id = get_category_id_by_name("Noninterest Income")
    inc_2008 = get_value_for_year_and_category(2008, cat_id)
    inc_2009 = get_value_for_year_and_category(2009, cat_id)
    avg_val = average_two_numbers(inc_2008, inc_2009)
    return ("%f" % avg_val).rstrip("0").rstrip(".")

# =============================================================================
# Helper: build a smolagents ToolCallingAgent (only if user requests an LLM)
# =============================================================================

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if tool is None or ToolCallingAgent is None or OpenAIModel is None:
        raise RuntimeError(
            "smolagents package is required for LLM mode but is not installed."
        )

    # --------------------------- TOOL WRAPPERS -----------------------------

    @tool
    def get_category_id_by_name_tool(name: str) -> int:
        """Return the internal *category_id* for a financial category label.

        Args:
            name: Exact text of the category name (e.g., "Noninterest Income").

        Returns:
            The integer identifier (category_id) associated with *name*.
        """
        return get_category_id_by_name(name)

    @tool
    def get_value_for_year_and_category_tool(year: int, category_id: int) -> float:
        """Return the reported amount (in billions) for a year & category.

        Args:
            year: Fiscal year of interest (e.g., 2009).
            category_id: The ID obtained from *get_category_id_by_name*.

        Returns:
            The numeric value in billions corresponding to the (year, category).
        """
        return get_value_for_year_and_category(year, category_id)

    @tool
    def average_two_numbers_tool(first: float, second: float) -> float:
        """Compute the arithmetic mean of two numbers.

        Args:
            first: First numeric operand.
            second: Second numeric operand.

        Returns:
            The arithmetic average of *first* and *second*.
        """
        return average_two_numbers(first, second)

    # ---------------- Distractor / auxiliary tools ------------------------

    @tool
    def list_available_categories_tool() -> List[str]:
        """List every financial category label present in the database.

        Returns:
            A list of category names (strings) sorted alphabetically.
        """
        return list_available_categories()

    @tool
    def get_interest_income_tool(year: int) -> float:
        """Return *Interest Income* for the requested fiscal year (distractor).

        Args:
            year: Fiscal year (e.g., 2010).

        Returns:
            Interest Income amount in billions.
        """
        return get_interest_income(year)

    @tool
    def get_random_footnote_tool(year: int) -> str:
        """Fetch a random footnote string for the provided year (pure noise).

        Args:
            year: Fiscal year for which to retrieve a footnote.

        Returns:
            An arbitrary footnote text.
        """
        return get_random_footnote(year)

    tools = [
        get_category_id_by_name_tool,
        get_value_for_year_and_category_tool,
        average_two_numbers_tool,
        list_available_categories_tool,
        get_interest_income_tool,
        get_random_footnote_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent

# =============================================================================
# Main CLI entry-point
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="dummy", help="LLM model (use 'dummy' for offline mode)")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ----------------------------- OFFLINE --------------------------------
    if args.model_name.lower() in {"dummy", "offline", "none"}:
        answer = _compute_answer_offline()
        verbose_payload = {
            "mode": "offline",
            "answer": answer,
            "explanation": "Deterministic computation, no LLM used.",
        }
    # ------------------------------ LLM -----------------------------------
    else:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = str(result.output).strip()

        # Ensure any complex objects in *messages* are serialised as strings
        def _serialise(obj):
            try:
                return obj.model_dump()  # type: ignore[attr-defined]
            except Exception:
                return str(obj)

        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "messages": [_serialise(m) for m in result.messages],
        }

    # --------------------------- persist outputs ---------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
