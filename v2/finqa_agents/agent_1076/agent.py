import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# third-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# domain-level helper functions (the augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_benefit_plan_categories,
    get_plans_by_category,
    get_plan_id,
    list_metrics_for_plan,
    get_plan_expense_by_id,
    compute_percentage_change,
    format_percentage,
    get_equity_comp_expense,  # distraction
    describe_plan,            # distraction
)

###############################################################################
# Wrap each domain helper in a smolagents Tool
###############################################################################


@_make_tool
def list_benefit_plan_categories_tool() -> List[str]:
    """Return every distinct benefit-plan *category* stored in the database.

    Returns:
        A list of strings such as ``["health", "retirement", "equity", ...]``.
    """

    return list_benefit_plan_categories()


@_make_tool
def get_plans_by_category_tool(category: str) -> List[str]:
    """Fetch all plan names that belong to *category*.

    Args:
        category: The category to filter on, e.g. ``"retirement"``.

    Returns:
        A list of plan names that fall under the provided category.
    """

    return get_plans_by_category(category)


@_make_tool
def get_plan_id_tool(plan_name: str) -> int:
    """Resolve the internal **plan_id** for *plan_name*.

    Args:
        plan_name: Exact name of the benefit plan.

    Returns:
        Integer identifier (primary key) corresponding to the plan.
    """

    return get_plan_id(plan_name)


@_make_tool
def list_metrics_for_plan_tool(plan_name: str) -> List[str]:
    """List all financial metrics recorded for *plan_name*.

    Args:
        plan_name: Name of the benefit plan of interest.

    Returns:
        A list such as ``["administrative", "contribution"]``.
    """

    return list_metrics_for_plan(plan_name)


@_make_tool
def get_plan_expense_by_id_tool(plan_id: int, fiscal_year: int, metric: str = "contribution") -> float:
    """Retrieve the dollar amount (in millions) for a given plan/year/metric.

    Args:
        plan_id: Internal identifier obtained via ``get_plan_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g., 2007).
        metric: The metric to query. Defaults to ``"contribution"``.

    Returns:
        The expense amount in **millions** of USD.
    """

    return get_plan_expense_by_id(plan_id, fiscal_year, metric)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The later-period value.
        old_value: The baseline, earlier-period value.

    Returns:
        Percentage change. Positive means an increase; negative a decrease.
    """

    return compute_percentage_change(new_value, old_value)


@_make_tool
def format_percentage_tool(pct: float) -> str:
    """Nicely format *pct* into a human-readable string.

    Args:
        pct: Raw percentage figure (e.g., 0, 12.345).

    Returns:
        A string such as ``"0%"`` or ``"12.35%"``.
    """

    return format_percentage(pct)

###############################################################################
# Distraction / supplementary tools – not required for the optimal chain
###############################################################################


@_make_tool
def get_equity_comp_expense_tool(plan_name: str, grant_year: int) -> Optional[float]:
    """Return equity-compensation expense for *plan_name*/*grant_year* (if any).

    Args:
        plan_name: Name of the equity compensation plan.
        grant_year: Grant year to query.

    Returns:
        Expense in millions, or ``None`` if no record exists.
    """

    return get_equity_comp_expense(plan_name, grant_year)


@_make_tool
def describe_plan_tool(plan_name: str) -> str:
    """Return a brief textual description of *plan_name* (informational only).

    Args:
        plan_name: Name of the benefit plan.

    Returns:
        A short synthetic description.
    """

    return describe_plan(plan_name)


# ---------------------------------------------------------------------------
# Build ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble a ToolCallingAgent wired to the wrapped tools above.

    Args:
        model_name: Chat model ID (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key (if required by backend).
        api_base: Alternative base URL for the OpenAI-compatible endpoint.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """

    wrapped_tools = [
        list_benefit_plan_categories_tool,
        get_plans_by_category_tool,
        get_plan_id_tool,
        list_metrics_for_plan_tool,
        get_plan_expense_by_id_tool,
        compute_percentage_change_tool,
        format_percentage_tool,
        # distraction tools
        get_equity_comp_expense_tool,
        describe_plan_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=wrapped_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full agent run output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & invoke
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    # Store a lightweight verbose record with messages & tool calls for debugging
    verbose_payload = {
        "output": result.output,
        "messages": [
            m.model_dump(exclude_none=True) if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
