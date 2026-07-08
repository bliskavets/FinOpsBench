import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _wrap
except ImportError as exc:  # pragma: no cover – the evaluation environment provides smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_plans,
    find_plan_id,
    list_fiscal_years_for_plan,
    get_component_expenses,
    get_total_plan_expense,
    compute_percentage_change,
    list_components,            # distractor
    get_market_metric_range,    # distractor
)

# ---------------------------------------------------------------------------
# Thin wrappers that expose the python functions as **smolagents** Tools.
# NOTE:  Each wrapper *must* have a Google-style "Args:" section describing
#        every parameter so that smolagents can derive the JSON schema.
# ---------------------------------------------------------------------------


@_wrap
def list_available_plans_tool() -> List[str]:
    """Return the names of every compensation / bonus plan stored in the DB."""
    return list_available_plans()


@_wrap
def find_plan_id_tool(plan_name_substring: str) -> Optional[int]:
    """Locate a plan by (partial) name and return its numeric identifier.

    Args:
        plan_name_substring: A keyword or phrase to search for inside the plan
            name (case-insensitive).

    Returns:
        The *plan_id* of the first matching plan, or ``None`` if no match is
        found.
    """
    return find_plan_id(plan_name_substring)


@_wrap
def list_fiscal_years_for_plan_tool(plan_id: int) -> List[int]:
    """List all fiscal years that contain expense rows for a given plan.

    Args:
        plan_id: Numeric identifier returned by ``find_plan_id_tool``.

    Returns:
        A sorted list of fiscal-year integers (e.g., ``[2015, 2016, 2017]``).
    """
    return list_fiscal_years_for_plan(plan_id)


@_wrap
def get_component_expenses_tool(plan_id: int, fiscal_year: int) -> List[Tuple[str, float]]:
    """Return a breakdown of component-level expenses for *plan_id* / *year*.

    Args:
        plan_id: Numeric identifier of the compensation plan.
        fiscal_year: The fiscal year of interest (e.g., ``2016``).

    Returns:
        A list of ``(component_name, amount_millions)`` tuples.
    """
    return get_component_expenses(plan_id, fiscal_year)


@_wrap
def get_total_plan_expense_tool(plan_id: int, fiscal_year: int) -> float:
    """Return the *total* expense (in millions of USD) for the plan & year.

    Args:
        plan_id: Numeric identifier of the compensation plan.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Total expense expressed in millions of U.S. dollars.
    """
    return get_total_plan_expense(plan_id, fiscal_year)


@_wrap
def compute_percentage_change_tool(start_amount: float, end_amount: float, decimals: int = 2) -> str:
    """Compute and format the percentage change from *start_amount* to *end_amount*.

    Args:
        start_amount: Original value (denominator).
        end_amount: New value (numerator).
        decimals: Number of decimal places in the formatted output.

    Returns:
        A string such as ``"76.81%"``.
    """
    return compute_percentage_change(start_amount, end_amount, decimals)

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (included to enlarge the search space)
# ---------------------------------------------------------------------------


@_wrap
def list_components_tool() -> List[str]:
    """Return all component names – *not required* for the main task."""
    return list_components()


@_wrap
def get_market_metric_range_tool(fiscal_year: int, metric: str) -> Optional[Tuple[float, float]]:
    """Return (min, max) for a market metric – irrelevant to compensation question.

    Args:
        fiscal_year: Four-digit fiscal year.
        metric: Name of the metric (e.g., ``"volatility"``).

    Returns:
        A ``(min_value, max_value)`` tuple or ``None`` if the metric is absent.
    """
    return get_market_metric_range(fiscal_year, metric)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a ToolCallingAgent wired to our tool wrappers."""

    tool_objs = [
        list_available_plans_tool,
        find_plan_id_tool,
        list_fiscal_years_for_plan_tool,
        get_component_expenses_tool,
        get_total_plan_expense_tool,
        compute_percentage_change_tool,
        # Distractors
        list_components_tool,
        get_market_metric_range_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple wrapper
    """Run the LLM agent and save the plain answer plus verbose trace."""

    parser = argparse.ArgumentParser(description="Run the compensation-expense QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the full agent interaction (reasoning, tool calls) will be saved",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs -------------------------------------------------------
    final_answer: str = agent_result.output.strip()
    Path(args.output).write_text(final_answer)

    verbose_payload: Any = {
        "output": agent_result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
