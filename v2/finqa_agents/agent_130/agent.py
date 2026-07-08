import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from smolagents import ToolCallingAgent, Tool
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    find_metric_ids_by_keyword,
    get_metric_value,
    get_metric_series,
    calculate_growth_rate,
    compute_year_over_year_growth,
    get_metric_description,
    get_average_metric_value,
    get_year_with_max_value,
)

###############################################################################
# Tool wrappers – every function MUST carry explicit type-hints for smolagents
###############################################################################

@make_tool
def list_available_metrics_tool() -> List[Tuple[str, str]]:
    """Return the catalog of metrics.

    Returns:
        list[tuple[str, str]]: Each tuple contains (metric_id, description).
    """
    return list_available_metrics()


@make_tool
def find_metric_ids_by_keyword_tool(keyword: str) -> List[str]:
    """Search metric descriptions for *keyword*.

    Args:
        keyword (str): Case-insensitive fragment, e.g. "fair value".

    Returns:
        list[str]: Matching metric identifiers.
    """
    return find_metric_ids_by_keyword(keyword)


@make_tool
def get_metric_value_tool(metric_id: str, year: int) -> float:
    """Fetch the value stored for (metric_id, year).

    Args:
        metric_id (str): Identifier from the catalog (e.g. "fair_value").
        year (int): Calendar year, e.g. 2009.

    Returns:
        float: Numeric value for that metric/year.
    """
    return get_metric_value(metric_id, year)


@make_tool
def get_metric_series_tool(metric_id: str, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a dict {year: value} for a metric across years.

    Args:
        metric_id (str): Metric identifier.
        start_year (int): First (inclusive) year.
        end_year (int): Last (inclusive) year.

    Returns:
        dict[int, float]: Mapping from year to value.
    """
    return get_metric_series(metric_id, start_year, end_year)


@make_tool
def calculate_growth_rate_tool(current_value: float, previous_value: float) -> float:
    """Compute percentage change between two numbers.

    Args:
        current_value (float): Value for the current period.
        previous_value (float): Value for the previous period.

    Returns:
        float: Percentage growth (rounded to one decimal place).
    """
    return calculate_growth_rate(current_value, previous_value)


@make_tool
def compute_year_over_year_growth_tool(metric_id: str, year: int) -> float:
    """Convenience wrapper for YoY growth.

    Args:
        metric_id (str): Metric identifier.
        year (int): Year for which to compute growth vs. year-1.

    Returns:
        float: Percentage growth from (year-1) to *year*.
    """
    return compute_year_over_year_growth(metric_id, year)


@make_tool
def get_metric_description_tool(metric_id: str) -> str:
    """Return the human-readable description for a metric.

    Args:
        metric_id (str): Identifier whose description is requested.

    Returns:
        str: Description text.
    """
    return get_metric_description(metric_id)

# ------------------- Auxiliary / distractor tools -------------------

@make_tool
def get_average_metric_value_tool(metric_id: str, start_year: int, end_year: int) -> float:
    """Compute the arithmetic mean for a metric over a period (distractor).

    Args:
        metric_id (str): Metric identifier.
        start_year (int): First year (inclusive).
        end_year (int): Last year (inclusive).

    Returns:
        float: Mean value across the specified range.
    """
    return get_average_metric_value(metric_id, start_year, end_year)


@make_tool
def get_year_with_max_value_tool(metric_id: str, start_year: int, end_year: int) -> int:
    """Return year with the maximum value for a metric (distractor).

    Args:
        metric_id (str): Metric identifier.
        start_year (int): First year (inclusive).
        end_year (int): Last year (inclusive).

    Returns:
        int: Year whose value of the metric is the largest in the range.
    """
    return get_year_with_max_value(metric_id, start_year, end_year)

###############################################################################
# Helper – assemble the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent pre-loaded with all domain tools."""

    tool_objects: List[Tool] = [
        list_available_metrics_tool,
        find_metric_ids_by_keyword_tool,
        get_metric_value_tool,
        get_metric_series_tool,
        calculate_growth_rate_tool,
        compute_year_over_year_growth_tool,
        get_metric_description_tool,
        get_average_metric_value_tool,
        get_year_with_max_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # detailed trace for debugging
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI – run the agent and save outputs
###############################################################################

def main() -> None:
    """Execute the agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the Kimco option-metrics LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to write full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist minimal answer
    Path(args.output).write_text(final_answer)

    # 5️⃣  Persist verbose trace for debugging / evaluation
    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
