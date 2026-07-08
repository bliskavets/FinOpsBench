import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for this script. Install it via\n        `pip install smolagents` before running.") from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (actual business tools)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after external check
    search_plans,
    list_period_labels,
    get_payment_period_amount,
    get_yearly_payment,
    sum_yearly_payments,
    get_random_employee_profile,
    list_employee_contributions,
)

###############################################################################
# Wrap each Python function with @tool so that *smolagents* can call it.
# Every docstring **must** document Args / Returns so that the automatic JSON
# schema generation succeeds.
###############################################################################

@_make_tool
def search_plans_tool(keyword: str) -> List[Tuple[int, str]]:
    """Search benefit / retirement plans.

    Args:
        keyword: Sub-string that must appear in *plan_name* (case-insensitive).

    Returns:
        A list of tuples ``(plan_id, plan_name)`` matching the search criteria,
        ordered by ``plan_id``.
    """
    return search_plans(keyword)


@_make_tool
def list_period_labels_tool(plan_id: int) -> List[str]:
    """List all period labels available for a plan.

    Args:
        plan_id: Identifier of the plan obtained from ``search_plans_tool``.

    Returns:
        A list of period labels (e.g. ``"2015"``, ``"2016-2020"``), ordered
        chronologically.
    """
    return list_period_labels(plan_id)


@_make_tool
def get_payment_period_amount_tool(plan_id: int, label: str) -> float:
    """Retrieve the anticipated benefit payment for a period label.

    Args:
        plan_id: Identifier of the plan.
        label: Period label such as ``"2015"`` or ``"2016-2020"``.

    Returns:
        Anticipated benefit payment *in millions of USD* for the specified
        period.
    """
    return get_payment_period_amount(plan_id, label)


# ---------------------------------------------------------------------------
# Alternative / finer-grained tools (not strictly required but may be useful)
# ---------------------------------------------------------------------------

@_make_tool
def get_yearly_payment_tool(plan_id: int, year: int) -> float:
    """Retrieve the anticipated payment for a single calendar year.

    Args:
        plan_id: Identifier of the plan.
        year: Calendar year (e.g. ``2017``).

    Returns:
        Anticipated benefit payment for that year (*millions of USD*).
    """
    return get_yearly_payment(plan_id, year)


@_make_tool
def sum_yearly_payments_tool(plan_id: int, start_year: int, end_year: int) -> float:
    """Sum yearly payments over an inclusive range.

    Args:
        plan_id: Identifier of the plan.
        start_year: First year in the range.
        end_year: Last year in the range (inclusive).

    Returns:
        Total anticipated benefit payments (*millions of USD*) for the period
        ``start_year … end_year``.
    """
    return sum_yearly_payments(plan_id, start_year, end_year)


# ---------------------------------------------------------------------------
# Distractor / noise tools (they do **not** help answer the main question)
# ---------------------------------------------------------------------------

@_make_tool
def get_random_employee_profile_tool() -> Dict[str, Any]:
    """Return a random employee profile (for distraction purposes).

    Args:
        None

    Returns:
        A dictionary representing a random employee (id, name, department, etc.).
    """
    return get_random_employee_profile()


@_make_tool
def list_employee_contributions_tool(employee_id: int) -> List[Tuple[int, int, float]]:
    """List historical contribution records for a given employee.

    Args:
        employee_id: Unique identifier of the employee.

    Returns:
        A list of tuples ``(year, plan_id, contribution_millions)`` ordered by
        year.
    """
    return list_employee_contributions(employee_id)


###############################################################################
# Helper to build the agent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to all declared tools.

    Args:
        model_name: LLM model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the LLM provider.
        api_base: Optional custom base URL for the LLM API.

    Returns:
        An initialised ``ToolCallingAgent`` ready to run.
    """

    tool_catalog = [
        search_plans_tool,
        list_period_labels_tool,
        get_payment_period_amount_tool,
        get_yearly_payment_tool,
        sum_yearly_payments_tool,
        # Noise tools --------------------------------------------------
        get_random_employee_profile_tool,
        list_employee_contributions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_catalog,
        model=model,
        max_steps=12,  # plenty for this task
        verbosity_level=20,  # expose reasoning in verbose log
        return_full_result=True,
    )


###############################################################################
# CLI entry point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-enabled LLM agent on the finance QA task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to save the agent's final answer (plain text)")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model id")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Create agent & run --------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
