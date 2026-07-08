import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (must be available in the runtime env)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but is not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers – imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_liability_categories,
    list_liability_metrics,
    get_available_years,
    get_liability_amount,
    get_total_liability_for_year,
    get_category_breakdown_for_year,
    compute_percentage_change,
    round_to_whole_percent,
)

###############################################################################
# Tool wrappers – every argument must be documented so smolagents can build  #
# the JSON schema required for structured tool calls.                         #
###############################################################################


@_make_tool
def list_liability_categories_tool() -> List[str]:
    """Return every liability category name stored in the database."""

    return list_liability_categories()


@_make_tool
def list_liability_metrics_tool() -> List[str]:
    """Return every liability metric name present in the database."""

    return list_liability_metrics()


@_make_tool
def get_available_years_tool() -> List[int]:
    """Return the calendar years for which *any* liability data exist."""

    return get_available_years()


@_make_tool
def get_liability_amount_tool(year: int, category: str, metric: str) -> float:
    """Fetch the monetary amount (in millions of USD) for a specific record.

    Args:
        year: The calendar year of interest (e.g., 2018).
        category: The liability category name (e.g., ``"sales_return_rebate_discount"``).
        metric: The liability metric name (e.g., ``"end_of_year"``).

    Returns:
        The amount (in millions of U.S. dollars) matching the inputs.
    """

    return get_liability_amount(year, category, metric)


@_make_tool
def get_total_liability_for_year_tool(year: int) -> float:
    """Return the sum of all liability amounts for the specified year.

    Args:
        year: Calendar year to aggregate (e.g., 2017).

    Returns:
        Total liability across every category & metric (millions USD).
    """

    return get_total_liability_for_year(year)


@_make_tool
def get_category_breakdown_for_year_tool(year: int) -> Dict[str, float]:
    """Return a mapping of *category ➜ aggregate amount* for one year.

    Args:
        year: Calendar year to analyse (e.g., 2018).

    Returns:
        Dictionary where keys are category names and values are amounts (millions USD).
    """

    return get_category_breakdown_for_year(year)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value*.

    Args:
        new_value: The newer/later value.
        old_value: The baseline/earlier value.

    Returns:
        Percentage change expressed as a floating-point number (e.g., 12.0).
    """

    return compute_percentage_change(new_value, old_value)


@_make_tool
def round_to_whole_percent_tool(value: float) -> int:
    """Round a floating-point percentage to the nearest integer percent.

    Args:
        value: Percentage expressed as a float (e.g., 11.7).

    Returns:
        Rounded whole-number percentage (e.g., 12).
    """

    return round_to_whole_percent(value)


# ---------------------------------------------------------------------------
# Internal helper – construct the ToolCallingAgent wired to our tools
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent with all declared tools."""

    tools = [
        list_liability_categories_tool,
        list_liability_metrics_tool,
        get_available_years_tool,
        get_liability_amount_tool,
        get_total_liability_for_year_tool,
        get_category_breakdown_for_year_tool,
        compute_percentage_change_tool,
        round_to_whole_percent_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,  # emit chain-of-thought + tool calls
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM-driven financial analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name to use via smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the chosen LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for non-OpenAI endpoints")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.to_json() if hasattr(m, "to_json") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()