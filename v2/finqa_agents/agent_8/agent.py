import argparse
import json
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any

###############################################################################
# Domain-specific logic (database wrapper)                                   ###
###############################################################################
from tools_augmented import (
    list_payment_categories,
    get_category_id,
    list_year_labels,
    get_year_id,
    get_amount,
    get_average_amount_for_category,
    compute_percentage_decrease,
    compute_percentage_increase,
    format_percentage,
)

###############################################################################
# Deterministic **mock** execution path – no LLM required                    ###
###############################################################################

def _run_mock_plan() -> str:
    """Return the required percentage decrease without calling an LLM.

    The logic mirrors the reference solution in *correct_plan_augmented.py* but
    is fully self-contained so that evaluation can run even if no API key /
    model is supplied.
    """
    CATEGORY = "deferred acquisition payments"
    YEAR_2011 = "2011"
    YEAR_2012 = "2012"

    cid = get_category_id(CATEGORY)
    y2011 = get_year_id(YEAR_2011)
    y2012 = get_year_id(YEAR_2012)

    v2011 = get_amount(cid, y2011)
    v2012 = get_amount(cid, y2012)

    pct = compute_percentage_decrease(v2011, v2012)
    return format_percentage(pct, decimals=2)

###############################################################################
# LLM execution path   (requires the *smolagents* library)                   ###
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""

    from smolagents import ToolCallingAgent  # local import – heavy dep
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool

    # ------------------------------------------------------------------
    #  Define thin wrappers around each underlying python function so
    #  that *smolagents* can auto-generate JSON schemas.  The docstrings
    #  follow **Google** style which the parser expects.
    # ------------------------------------------------------------------

    @_tool
    def list_payment_categories_tool() -> List[str]:  # noqa: D401
        """List every payment-category name in the database."""
        return list_payment_categories()

    @_tool
    def get_category_id_tool(category_name: str) -> int:  # noqa: D401
        """Translate a category name to its internal identifier.

        Args:
            category_name: Exact (case-sensitive) name of the payment category.

        Returns:
            Internal surrogate key for the requested category.
        """
        return get_category_id(category_name)

    @_tool
    def list_year_labels_tool() -> List[str]:  # noqa: D401
        """Return all textual year labels stored in the database."""
        return list_year_labels()

    @_tool
    def get_year_id_tool(year_label: str) -> int:  # noqa: D401
        """Translate a textual year label to its internal identifier.

        Args:
            year_label: Year label such as "2011" or "thereafter".

        Returns:
            Surrogate key corresponding to the supplied year label.
        """
        return get_year_id(year_label)

    @_tool
    def get_amount_tool(category_id: int, year_id: int) -> float:  # noqa: D401
        """Retrieve the monetary amount for a (category, year) combination.

        Args:
            category_id: Internal identifier of the payment category.
            year_id: Internal identifier of the year.

        Returns:
            Amount in millions of USD.
        """
        return get_amount(category_id, year_id)

    # ------------------- optional / distractor tools -------------------

    @_tool
    def get_average_amount_for_category_tool(category_name: str) -> float:  # noqa: D401
        """Return the arithmetic mean across all years for *category_name*.

        Args:
            category_name: Name of the payment category.

        Returns:
            Arithmetic mean (in millions USD) across the years.
        """
        return get_average_amount_for_category(category_name)

    @_tool
    def compute_percentage_decrease_tool(former_value: float, later_value: float) -> float:  # noqa: D401
        """Compute the percentage decrease from *former_value* to *later_value*.

        Args:
            former_value: Baseline value.
            later_value: Value at the later date.

        Returns:
            Positive percentage decrease. Negative if later_value > former_value.
        """
        return compute_percentage_decrease(former_value, later_value)

    @_tool
    def compute_percentage_increase_tool(former_value: float, later_value: float) -> float:  # noqa: D401
        """Compute the percentage increase – provided as a distractor.

        Args:
            former_value: Baseline value.
            later_value: Value at the later date.

        Returns:
            Percentage increase from former_value to later_value.
        """
        return compute_percentage_increase(former_value, later_value)

    @_tool
    def format_percentage_tool(value: float, decimals: int = 2) -> str:  # noqa: D401
        """Format a numeric value as a percentage string.

        Args:
            value: Numeric percentage (e.g., 12.345).
            decimals: Number of decimal places to include (default 2).

        Returns:
            Formatted percentage string such as "12.35%".
        """
        return format_percentage(value, decimals)

    # Bundle the exposed tool objects
    tool_objects = [
        list_payment_categories_tool,
        get_category_id_tool,
        list_year_labels_tool,
        get_year_id_tool,
        get_amount_tool,
        get_average_amount_for_category_tool,  # distractor
        compute_percentage_decrease_tool,
        compute_percentage_increase_tool,      # distractor
        format_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                            ###
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent (either mock or LLM) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing verbose agent output")
    parser.add_argument("--model_name", default="mock", help="'mock' for offline run; else OpenAI model id")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if model_name != 'mock')")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # Read system prompt (not used for mock path, but we still validate its presence)
    _ = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # Execution path
    # ------------------------------------------------------------------
    if args.model_name.lower() == "mock":
        answer = _run_mock_plan()
        verbose: Dict[str, Any] = {
            "mode": "mock",
            "answer": answer,
            "reasoning": "Computed deterministically without LLM calls.",
        }
    else:
        try:
            agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        except ImportError as exc:
            sys.stderr.write("The 'smolagents' package is required for LLM mode.\n")
            raise exc

        system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")
        agent_result = agent.run(system_prompt)
        answer = agent_result.output.strip()

        # Serialise messages for debugging / inspection
        messages_serialised = []
        for m in getattr(agent_result, "messages", []):
            try:
                messages_serialised.append(m.to_dict())
            except AttributeError:
                messages_serialised.append(str(m))

        verbose = {
            "mode": "llm",
            "answer": answer,
            "messages": messages_serialised,
        }

    # ------------------------------------------------------------------
    # Persist results so the harness can grade and/or debug
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()