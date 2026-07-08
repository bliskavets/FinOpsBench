import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by eval harness
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_expense_category_id,
    list_years_with_expense,
    get_expense_amount,
    get_expenses_for_year,
    calculate_percent_increase,
    get_total_lease_commitment,
    get_performance_share_fair_value,
)

###############################################################################
# Wrap each domain function in a smolagents-compatible Tool object
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return a list of all expense categories (sorted alphabetically)."""

    return list_expense_categories()


@_make_tool
def get_expense_category_id_tool(category_name: str) -> int:
    """Return the internal identifier for *category_name*.

    Args:
        category_name: Human-readable name of an expense category 
            (e.g., "Rent Expense").
    Returns:
        Integer primary-key value representing the category.
    """

    return get_expense_category_id(category_name)


@_make_tool
def list_years_with_expense_tool(category_id: int) -> List[int]:
    """List fiscal years that contain data for *category_id*.

    Args:
        category_id: Numeric id obtained from ``get_expense_category_id``.
    Returns:
        A sorted list of fiscal years for which the category has data.
    """

    return list_years_with_expense(category_id)


@_make_tool
def get_expense_amount_tool(category_id: int, year: int) -> float:
    """Return the amount (in millions USD) for *category_id* in *year*.

    Args:
        category_id: Numeric id for an expense category.
        year: Fiscal year to query (e.g., 2012).
    Returns:
        Expense amount expressed in millions of U.S. dollars.
    """

    return get_expense_amount(category_id, year)


@_make_tool
def get_expenses_for_year_tool(year: int) -> Dict[str, float]:
    """Return a mapping ``{category_name: amount}`` for the given *year*.

    Args:
        year: Fiscal year (e.g., 2013).
    Returns:
        Dictionary mapping category names to amounts (millions USD).
    """

    return get_expenses_for_year(year)


@_make_tool
def calculate_percent_increase_tool(old_value: float, new_value: float) -> float:
    """Compute the percent increase from *old_value* to *new_value*.

    Args:
        old_value: Base value.
        new_value: New value.
    Returns:
        Raw percent increase (e.g., 5.6 for a 5.6 % increase).
    """

    return calculate_percent_increase(old_value, new_value)


# ------------------- Distractor / non-essential tools ----------------------


@_make_tool
def get_total_lease_commitment_tool(year: int) -> float:
    """Return the combined lease commitment for *year*.

    Args:
        year: Fiscal year for which total lease commitment is requested.
    Returns:
        Amount expressed in millions of U.S. dollars.
    Note:
        This tool is *not* required for the optimal solution and exists only
        as a potential distraction.
    """

    return get_total_lease_commitment(year)


@_make_tool
def get_performance_share_fair_value_tool(grant_year: int) -> float:
    """Return fair value (USD) of performance-based shares granted in *grant_year*.

    Args:
        grant_year: Year in which the performance-based shares were granted.
    Returns:
        Grant-date fair value expressed in U.S. dollars.
    Note:
        This tool is also a distraction and is not needed for the target task.
    """

    return get_performance_share_fair_value(grant_year)


###############################################################################
# Helper: build the ToolCallingAgent instance
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a smolagents ``ToolCallingAgent`` wired to our tools."""

    tool_objects: List[Tool] = [
        list_expense_categories_tool,
        get_expense_category_id_tool,
        list_years_with_expense_tool,
        get_expense_amount_tool,
        get_expenses_for_year_tool,
        calculate_percent_increase_tool,
        # Distractors
        get_total_lease_commitment_tool,
        get_performance_share_fair_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # generous budget for exploration
        verbosity_level=20,  # include tool-call traces in verbose payload
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point – orchestrates agent run & persists outputs
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent using smolagents & OpenAI chat models.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store full agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var OPENAI_API_KEY is also respected)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent instance
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Execute agent
    result = agent.run(system_prompt)

    # ``run`` may return a plain string or a structured result with ``output``
    if isinstance(result, str):
        final_answer = result.strip()
        verbose_payload: Dict[str, Any] = {"output": final_answer}
    else:  # assume ToolAgentResult (current smolagents default)
        final_answer = getattr(result, "output", str(result)).strip()
        verbose_payload = {
            "output": final_answer,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
                for m in getattr(result, "messages", [])
            ],
        }

    # 4️⃣  Persist outputs for the evaluation harness
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
