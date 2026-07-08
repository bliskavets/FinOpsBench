import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as e:  # pragma: no cover – evaluation infra provides the pkg
    raise ImportError(
        "The 'smolagents' package is required. Install via `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific Python functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    fetch_business_unit_id,
    list_metric_names,
    fetch_metric_id,
    fetch_metric_value_by_ids,
    calculate_percentage,
    get_random_metric_value,
    get_average_metric_across_units,
)

###############################################################################
# Wrap each callable with the smolagents @tool decorator so that the language
# model can invoke them through the "tool" message type.
###############################################################################

@_make_tool
def list_business_units_tool() -> List[str]:
    """Return every business-unit name that exists in the database."""


@_make_tool
def fetch_business_unit_id_tool(name: str) -> int:
    """Return the internal numeric identifier of a business unit.

    Args:
        name: The business-unit name as provided by ``list_business_units()``.

    Returns:
        Integer primary-key (``id``) for the requested business unit.
    """
    return fetch_business_unit_id(name)


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return the list of all metric names recorded in the warehouse."""


@_make_tool
def fetch_metric_id_tool(metric_name: str) -> int:
    """Return the internal numeric identifier of a metric.

    Args:
        metric_name: The metric name (e.g. ``"non_interest_revenue"``).

    Returns:
        Integer primary-key (``id``) for the requested metric.
    """
    return fetch_metric_id(metric_name)


@_make_tool
def fetch_metric_value_by_ids_tool(business_unit_id: int, year: int, metric_id: int) -> float:
    """Return a numeric figure (in millions of dollars) for a specific observation.

    Args:
        business_unit_id: Primary-key obtained via ``fetch_business_unit_id()``.
        year: Fiscal year of interest (e.g. ``2009``).
        metric_id: Primary-key obtained via ``fetch_metric_id()``.

    Returns:
        The metric value expressed in millions of USD.
    """
    return fetch_metric_value_by_ids(business_unit_id, year, metric_id)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> str:
    """Return ``numerator / denominator`` as a whole-number percentage string.

    Args:
        numerator: The numerator of the fraction.
        denominator: The denominator of the fraction (must be non-zero).

    Returns:
        Percentage string rounded to the nearest whole percent, e.g. ``"97%"``.
    """
    return calculate_percentage(numerator, denominator)

###############################################################################
# Distractor / supplementary tools – truthful but not required for the task
###############################################################################

@_make_tool
def get_random_metric_value_tool(year: int) -> float:
    """Return a random metric value for the given fiscal year.

    Args:
        year: Fiscal year (e.g. ``2008``).

    Returns:
        A randomly sampled metric value (in millions of USD). Mostly a decoy.
    """
    return get_random_metric_value(year)


@_make_tool
def get_average_metric_across_units_tool(metric_name: str, year: int) -> float:
    """Return the average value of a metric across all business units.

    Args:
        metric_name: Name of the metric (e.g. ``"net_interest_revenue"``).
        year: Fiscal year (e.g. ``2007``).

    Returns:
        Average value (in millions of USD) across business units. Provided as a
        distraction; not required for the optimal solution path.
    """
    return get_average_metric_across_units(metric_name, year)

###############################################################################
# Helper to construct the ToolCallingAgent                                   #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objs: List[Tool] = [
        list_business_units_tool,
        fetch_business_unit_id_tool,
        list_metric_names_tool,
        fetch_metric_id_tool,
        fetch_metric_value_by_ids_tool,
        calculate_percentage_tool,
        get_random_metric_value_tool,
        get_average_metric_across_units_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=0,  # increase locally for debugging
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calls.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file with the agent's reasoning and tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent & run it
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist answer & full verbose trace
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
