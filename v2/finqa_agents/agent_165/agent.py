import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # noqa: N811 – third-party names
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator used to expose functions
except ImportError as exc:  # pragma: no cover – the eval infra installs smolagents
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic: imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_interest_expense_for_quarter,
    get_all_quarterly_interest_expenses,
    aggregate_interest_expense_for_year,
    calculate_percentage_change,
    # Distraction / supplementary helpers
    get_metric_names,
    get_metric_value,
    calculate_metric_growth,
    get_random_financial_tip,
)

# ════════════════════════════════════════════════════════════════════════════
# 1. Wrap every underlying Python function with @tool so the LLM can call it.
#    The smolagents library requires that every parameter appearing in the
#    signature is documented in the docstring (Google-style or Numpy-style).
# ════════════════════════════════════════════════════════════════════════════


@tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return every fiscal year for which data exists in the database.

    Returns:
        List[int]: Sorted list of available fiscal years (e.g., [2004, 2005, …]).
    """

    return list_available_fiscal_years()


@tool
def get_interest_expense_for_quarter_tool(year: int, quarter: int) -> float:
    """Return Ball Corp.’s interest expense for a specific quarter.

    Args:
        year (int): Fiscal year (e.g., 2005).
        quarter (int): Quarter number (1, 2, 3 or 4).

    Returns:
        float: Interest expense expressed in millions of USD for the requested
            quarter.
    """

    return get_interest_expense_for_quarter(year, quarter)


@tool
def get_all_quarterly_interest_expenses_tool(year: int) -> List[float]:
    """Return the four quarterly interest-expense values for the given year.

    Args:
        year (int): Fiscal year for which to fetch the four quarterly numbers.

    Returns:
        List[float]: A list of exactly four floats corresponding to Q1–Q4
            interest expense (in millions USD), ordered chronologically.
    """

    return get_all_quarterly_interest_expenses(year)


@tool
def aggregate_interest_expense_for_year_tool(year: int) -> float:
    """Return the full-year interest expense obtained by summing the quarters.

    Args:
        year (int): Fiscal year whose annual interest expense is desired.

    Returns:
        float: Total interest expense for the fiscal year (millions USD).
    """

    return aggregate_interest_expense_for_year(year)


@tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline value.
        new_value (float): Comparison value.

    Returns:
        float: Percent change.  For example, 15.5 corresponds to a 15.5 % rise.
    """

    return calculate_percentage_change(old_value, new_value)


# ────────────────────────────────────────────────────────────────────────────
# Distraction / supplementary tools – *not* required but available.
# ────────────────────────────────────────────────────────────────────────────


@tool
def get_metric_names_tool() -> List[str]:
    """Return the names of other (irrelevant) financial metrics stored.

    Returns:
        List[str]: Alphabetically sorted list of metric names.
    """

    return get_metric_names()


@tool
def get_metric_value_tool(year: int, metric_name: str) -> float:
    """Return the value of a specific metric for a given year.

    Args:
        year (int): Fiscal year (e.g., 2006).
        metric_name (str): Name of the metric as returned by
            ``get_metric_names_tool``.

    Returns:
        float: Metric value (units vary per metric; irrelevant here).
    """

    return get_metric_value(year, metric_name)


@tool
def calculate_metric_growth_tool(metric_name: str, year1: int, year2: int) -> float:
    """Compute the percentage change in a metric between two years.

    Args:
        metric_name (str): Name of the metric.
        year1 (int): Starting fiscal year.
        year2 (int): Ending fiscal year.

    Returns:
        float: Percentage growth (positive or negative).
    """

    return calculate_metric_growth(metric_name, year1, year2)


@tool
def get_random_financial_tip_tool() -> str:
    """Return a random personal-finance tip (purely for distraction).

    Returns:
        str: A randomly selected tip.
    """

    return get_random_financial_tip()


# ════════════════════════════════════════════════════════════════════════════
# 2. Build the ToolCallingAgent instance wired to the above tools.
# ════════════════════════════════════════════════════════════════════════════

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create the smolagents ``ToolCallingAgent`` with all tool wrappers.

    Args:
        model_name (str): Chat-model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Override for the API base URL, if needed.

    Returns:
        ToolCallingAgent: Configured agent ready to execute the task.
    """

    tools = [
        list_available_fiscal_years_tool,
        get_interest_expense_for_quarter_tool,
        get_all_quarterly_interest_expenses_tool,
        aggregate_interest_expense_for_year_tool,
        calculate_percentage_change_tool,
        # supplementary / noise tools
        get_metric_names_tool,
        get_metric_value_tool,
        calculate_metric_growth_tool,
        get_random_financial_tip_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,
    )


# ════════════════════════════════════════════════════════════════════════════
# 3. CLI entry-point: run agent and save outputs.
# ════════════════════════════════════════════════════════════════════════════

def main() -> None:  # noqa: D401 – imperative entry-point docstring not needed
    parser = argparse.ArgumentParser(description="Run the Ball-Corp financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model")
    parser.add_argument("--api_base", default=None, help="Base URL for the API (if not default)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
