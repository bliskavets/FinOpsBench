import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific callable functions (from the augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_compensation_components,
    get_component_amount,
    compute_sum,
    get_stock_comp_total_via_view,
    list_tax_benefits,
    get_tax_benefit_amount,
    absolute_value,
    compute_rate,
    # Distractors
    get_department_salary_total,
    get_other_expenses,
)

# =============================================================================
# Wrap each Python callable with the `@make_tool` decorator so that the LLM can
# invoke it.  IMPORTANT: smolagents requires *both* proper type annotations on
# the function signature *and* a docstring that describes Args / Returns.
# =============================================================================

@make_tool
def list_compensation_components_tool(year: int) -> List[Tuple[str, float]]:
    """Return individual stock-compensation components for *year*.

    Args:
        year: Fiscal year of interest (e.g., 2015).

    Returns:
        A list of (component, amount) tuples, for example::
            [("options", 2.0), ("rsus", 8.0), ("espp", 1.0)]
    """
    return list_compensation_components(year)


@make_tool
def get_component_amount_tool(year: int, component: str) -> float:
    """Fetch the monetary amount for a single stock-compensation *component*.

    Args:
        year: Fiscal year (e.g., 2015).
        component: Component name ("options", "rsus", or "espp").

    Returns:
        Monetary amount in USD millions.
    """
    return get_component_amount(year, component)


@make_tool
def compute_sum_tool(numbers: List[float]) -> float:
    """Compute the arithmetic sum of *numbers*.

    Args:
        numbers: A list of numeric values.

    Returns:
        The sum of the supplied numbers.
    """
    return compute_sum(numbers)


@make_tool
def get_stock_comp_total_via_view_tool(year: int) -> float:
    """Return total stock-based compensation for *year* using a SQL view.

    Args:
        year: Fiscal year (e.g., 2015).

    Returns:
        Total stock-based compensation (USD millions).
    """
    return get_stock_comp_total_via_view(year)


@make_tool
def list_tax_benefits_tool(year: int) -> List[Tuple[str, float]]:
    """List all tax-benefit entries for *year*.

    Args:
        year: Fiscal year (e.g., 2015).

    Returns:
        List of (benefit_type, amount) tuples. Amounts are typically negative.
    """
    return list_tax_benefits(year)


@make_tool
def get_tax_benefit_amount_tool(year: int, benefit_type: str = "stock_comp") -> float:
    """Return the monetary amount for a specified *benefit_type* in *year*.

    Args:
        year: Fiscal year (e.g., 2015).
        benefit_type: Benefit type identifier (default: "stock_comp").

    Returns:
        Monetary amount (usually negative for benefits) in USD millions.
    """
    return get_tax_benefit_amount(year, benefit_type)


@make_tool
def absolute_value_tool(value: float) -> float:
    """Return the absolute value of *value*.

    Args:
        value: Numeric input (positive or negative).

    Returns:
        Absolute value of *value*.
    """
    return absolute_value(value)


@make_tool
def compute_rate_tool(numerator: float, denominator: float, as_percentage: bool = True) -> float:
    """Compute *numerator* ÷ *denominator* (optionally as a percent).

    Args:
        numerator: Numerator in the ratio.
        denominator: Denominator in the ratio.
        as_percentage: If True, multiply the result by 100.

    Returns:
        The resulting ratio, optionally expressed as a percentage.
    """
    return compute_rate(numerator, denominator, as_percentage)

# ------------------------------ Distractor tools -----------------------------

@make_tool
def get_department_salary_total_tool(department_name: str) -> float:
    """Return total salary expense for a department (distractor).

    Args:
        department_name: Department name (e.g., "Finance").

    Returns:
        Total salary expense (USD millions).
    """
    return get_department_salary_total(department_name)


@make_tool
def get_other_expenses_tool(year: int, category: str) -> float:
    """Return other operating expenses for *year* and *category* (distractor).

    Args:
        year: Fiscal year (e.g., 2015).
        category: Expense category (e.g., "marketing").

    Returns:
        Total amount (USD millions).
    """
    return get_other_expenses(year, category)

# Collect all tool objects in a list that we will give to the agent
TOOLS = [
    list_compensation_components_tool,
    get_component_amount_tool,
    compute_sum_tool,
    get_stock_comp_total_via_view_tool,
    list_tax_benefits_tool,
    get_tax_benefit_amount_tool,
    absolute_value_tool,
    compute_rate_tool,
    # Distractors
    get_department_salary_total_tool,
    get_other_expenses_tool,
]

# =============================================================================
# Helper to build the ToolCallingAgent
# =============================================================================

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the chosen LLM backend."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=0,
    )


# =============================================================================
# CLI entry-point
# =============================================================================


def main() -> None:  # noqa: D401
    """Run the LLM-powered agent and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the stock-compensation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to write full agent result")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())
    Path(args.output_verbose).write_text(json.dumps(result, default=str, indent=2))


if __name__ == "__main__":
    main()
