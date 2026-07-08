import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    search_metrics,
    get_metric_value,
    get_metric_values,
    calculate_percent_change,
    get_revenue,
    get_diluted_net_income_available_for_common_shares,
    get_random_finance_quote,
)

# ---------------------------------------------------------------------------
# Wrap each helper as a smolagents Tool.  IMPORTANT: each docstring must list
# "Args:" and "Returns:" sections so that *smolagents* can derive the JSON
# schema automatically.
# ---------------------------------------------------------------------------


@_tool
def list_available_years_tool() -> List[int]:
    """Return every fiscal year stored in the finance database.

    Returns:
        A list of fiscal years (ascending order).
    """
    return list_available_years()


@_tool
def search_metrics_tool(keyword: str) -> List[Dict[str, Any]]:
    """Search metric names and descriptions for a *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside metric names/descriptions.

    Returns:
        A list of dictionaries.  Each dict has keys ``metric_id``, ``name`` and
        ``description``.
    """
    return search_metrics(keyword)


@_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Return the numeric value for a single (metric_id, year) pair.

    Args:
        metric_id: Primary-key of the metric.
        year: Fiscal year to fetch.

    Returns:
        Metric value expressed in *thousands* of USD.
    """
    return get_metric_value(metric_id, year)


@_tool
def get_metric_values_tool(metric_id: int, years: List[int]) -> Dict[int, float]:
    """Return values for *metric_id* over multiple *years*.

    Args:
        metric_id: Metric identifier.
        years: List of fiscal years.

    Returns:
        Mapping ``{year: value}`` (values in thousands of USD).
    """
    return get_metric_values(metric_id, years)


@_tool
def calculate_percent_change_tool(previous_value: float, current_value: float) -> float:
    """Compute percent change using ``(previous − current) / current × 100``.

    Args:
        previous_value: The earlier period's numeric value.
        current_value: The later period's numeric value (denominator).

    Returns:
        Percent change expressed as a float.  Example: 42.6
    """
    return calculate_percent_change(previous_value, current_value)


# -------------------------- Distractor / fun tools --------------------------


@_tool
def get_revenue_tool(year: int) -> float:
    """Return company *revenues* for the specified year (distractor).

    Args:
        year: Fiscal year.

    Returns:
        Revenues in thousands of USD.
    """
    return get_revenue(year)


@_tool
def get_diluted_net_income_available_for_common_shares_tool(year: int) -> float:
    """Return *diluted* net income available for common shares (distractor).

    Args:
        year: Fiscal year.

    Returns:
        Diluted net income in thousands of USD.
    """
    return get_diluted_net_income_available_for_common_shares(year)


@_tool
def get_random_finance_quote_tool() -> str:
    """Return a random, motivational finance quote (irrelevant).

    Returns:
        A random quote as a string.
    """
    return get_random_finance_quote()


# ---------------------------------------------------------------------------
# Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to our finance tools.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key: OpenAI API key.
        api_base: Optional alternative base URL.

    Returns:
        Configured ToolCallingAgent instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    tools = [
        list_available_years_tool,
        search_metrics_tool,
        get_metric_value_tool,
        get_metric_values_tool,
        calculate_percent_change_tool,
        get_revenue_tool,
        get_diluted_net_income_available_for_common_shares_tool,
        get_random_finance_quote_tool,
    ]
    return ToolCallingAgent(model=model, tools=tools, max_steps=12, return_full_result=True)


# ---------------------------------------------------------------------------
# CLI entry-point – mirrors the contract expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt .txt file")
    parser.add_argument("--output", required=True, help="Where the agent's short answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Where the verbose JSON run-log will be written")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env OR CLI)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Spin-up agent and execute
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip())
    Path(args.output_verbose).write_text(
        json.dumps({"output": run_result.output, "messages": run_result.messages}, indent=2, default=str)
    )


if __name__ == "__main__":
    main()
