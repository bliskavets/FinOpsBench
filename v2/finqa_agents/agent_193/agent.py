import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Try importing smolagents – available in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Import the business-logic functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_capital_plan_id,
    list_budget_categories,
    get_category_id_by_name,
    get_allocations_for_plan,
    get_allocation_amount,
    convert_to_millions,
    get_audit_trail_for_allocation,  # <-- purposefully a distraction
)

###############################################################################
# 1.  Thin wrappers with *rich* docstrings.  The `@make_tool` decorator reads
#     those docstrings to automatically generate the JSON schema that will be
#     sent to the LLM for function-calling.  **Every argument must be described
#     explicitly** – otherwise smolagents will raise an exception.
###############################################################################


@make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years that have an associated capital plan.

    Returns:
        List[int]: A sorted list of fiscal years for which a capital plan is
        recorded in the database.
    """
    return list_available_years()


@make_tool
def get_capital_plan_id_tool(year: int) -> int:
    """Retrieve the *internal* identifier of the capital plan for `year`.

    Args:
        year (int): The fiscal year of interest (e.g. ``2015``).

    Returns:
        int: Primary-key value (``plan_id``) in the ``capital_plans`` table.
    """
    return get_capital_plan_id(year)


@make_tool
def list_budget_categories_tool() -> List[str]:
    """List every budget-category name defined in the catalogue.

    Returns:
        List[str]: Alphabetically sorted list of category names such as
        ``"total"``, ``"ptc"``, etc.
    """
    return list_budget_categories()


@make_tool
def get_category_id_by_name_tool(name: str) -> int:
    """Translate a *category name* into its numeric identifier.

    Args:
        name (str): The human-friendly category label (case-insensitive),
            e.g. ``"ptc"`` or ``"total"``.

    Returns:
        int: Primary-key value of that category in the ``budget_categories``
        table.
    """
    return get_category_id_by_name(name)


@make_tool
def get_allocations_for_plan_tool(plan_id: int) -> List[Dict[str, Any]]:
    """Return **all** allocation rows linked to a capital plan.

    Args:
        plan_id (int): Internal identifier obtained from
            :pyfunc:`get_capital_plan_id_tool`.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``category_id``, ``amount`` and
        ``unit`` ("billion" or "million").
    """
    return get_allocations_for_plan(plan_id)


@make_tool
def get_allocation_amount_tool(plan_id: int, category_id: int) -> Tuple[float, str]:
    """Return the amount & unit for a specific allocation.

    Args:
        plan_id (int): Identifier of the capital plan (see
            :pyfunc:`get_capital_plan_id_tool`).
        category_id (int): Identifier of the budget category (see
            :pyfunc:`get_category_id_by_name_tool`).

    Returns:
        Tuple[float, str]: ``(amount, unit)`` where *unit* is either
        ``"billion"`` or ``"million"``.
    """
    return get_allocation_amount(plan_id, category_id)


@make_tool
def convert_to_millions_tool(amount: float, unit: str) -> float:
    """Convert a monetary amount to *millions* of USD.

    Args:
        amount (float): Monetary magnitude as captured in the database.
        unit (str): Original unit associated with the amount – must be either
            ``"billion"`` or ``"million"``.

    Returns:
        float: The value expressed in **millions of dollars**.
    """
    return convert_to_millions(amount, unit)


@make_tool
def get_audit_trail_for_allocation_tool(allocation_id: int) -> List[Dict[str, Any]]:
    """Return the audit-trail for an allocation (**distraction tool**).

    Args:
        allocation_id (int): Identifier of the allocation whose history is
            requested.

    Returns:
        List[Dict[str, Any]]: Chronological list of change events.  *Not* needed
        to solve the target question – provided only to increase search space.
    """
    return get_audit_trail_for_allocation(allocation_id)


###############################################################################
# 2.  Helper function to build an agent instance bundling the above tools with
#     an OpenAI-compatible chat model.
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a :class:`ToolCallingAgent` ready for use."""

    tools = [
        list_available_years_tool,
        get_capital_plan_id_tool,
        list_budget_categories_tool,
        get_category_id_by_name_tool,
        get_allocations_for_plan_tool,
        get_allocation_amount_tool,
        convert_to_millions_tool,
        get_audit_trail_for_allocation_tool,  # *decoy*
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# 3.  Command-line interface
###############################################################################

def main() -> None:
    """Run the agent with the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent (tool-calling).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full interaction")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Extract the final answer + full message history in a version-agnostic way
    if isinstance(run_result, dict):  # older smolagents versions
        final_answer: str = str(run_result.get("output", "")).strip()
        messages_raw = run_result.get("messages", [])
    else:  # newer versions return an object
        final_answer = str(getattr(run_result, "output", "")).strip()
        messages_raw = getattr(run_result, "messages", [])

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = json.dumps(
        {"output": final_answer, "messages": messages_raw},
        indent=2,
        default=str,  # ensure serialisation of any non-JSON native objects
    )
    Path(args.output_verbose).write_text(verbose_payload, encoding="utf-8")


if __name__ == "__main__":
    main()
