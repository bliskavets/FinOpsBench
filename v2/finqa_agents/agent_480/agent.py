import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# REAL tool implementations (augmented tool-set)                             
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_facilities_by_keyword,
    get_facility_id,
    list_metrics_for_facility_year,
    get_metric_value,
    calculate_percentage,
    list_regions,
    get_facilities_in_region,
    get_random_metric_summary,
)

###############################################################################
#                         WRAP PY FUNCTIONS AS TOOLS                         #
###############################################################################

@_tool
def search_facilities_by_keyword_tool(keyword: str) -> List[str]:
    """Return facility names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for within the facility name.

    Returns:
        A list of matching facility names sorted alphabetically.
    """
    return search_facilities_by_keyword(keyword)


@_tool
def get_facility_id_tool(facility_name: str) -> Optional[int]:
    """Return the internal numeric identifier for *facility_name*.

    Args:
        facility_name: Exact name of the facility as stored in the system.

    Returns:
        The facility's ID or ``null`` if it cannot be found.
    """
    return get_facility_id(facility_name)


@_tool
def list_metrics_for_facility_year_tool(facility_id: int, fiscal_year: int) -> List[str]:
    """List metric names recorded for a facility in a given fiscal year.

    Args:
        facility_id: Internal numeric ID of the facility.
        fiscal_year: Four-digit fiscal year (e.g. 2010).

    Returns:
        A list of metric names (strings). If no metrics exist, returns an empty list.
    """
    return list_metrics_for_facility_year(facility_id, fiscal_year)


@_tool
def get_metric_value_tool(facility_id: int, fiscal_year: int, metric_name: str) -> Optional[float]:
    """Retrieve the *value_million* for a metric.

    Args:
        facility_id: Internal numeric ID of the facility.
        fiscal_year: Four-digit fiscal year.
        metric_name: Name of the metric, e.g. ``"carrying_value"``.

    Returns:
        The metric's value (float, millions of USD) or ``null`` when absent.
    """
    return get_metric_value(facility_id, fiscal_year, metric_name)


@_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> Optional[float]:
    """Compute a percentage.

    Args:
        part: Numerator value.
        whole: Denominator value.
        decimals: Number of decimal places to round to (default = 1).

    Returns:
        ``(part / whole) * 100`` rounded to *decimals* places or ``null`` if invalid.
    """
    return calculate_percentage(part, whole, decimals)


@_tool
def list_regions_tool() -> List[str]:
    """List every geographic region recognised by the system.

    Returns:
        Alphabetically-sorted list of region names.
    """
    return list_regions()


@_tool
def get_facilities_in_region_tool(region_name: str) -> List[str]:
    """List facilities located inside *region_name*.

    Args:
        region_name: Human-readable region name (e.g. ``"North America"``).

    Returns:
        A list of facility names that belong to the region.
    """
    return get_facilities_in_region(region_name)


@_tool
def get_random_metric_summary_tool() -> str:
    """Return an arbitrary sentence about a random facility metric.

    Primarily provided as a distraction; **not** necessary for the optimal plan.

    Returns:
        A single-sentence string.
    """
    return get_random_metric_summary()

###############################################################################
#                     AGENT CONSTRUCTION / CONFIGURATION                     #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a smolagents ToolCallingAgent wired to every declared tool."""

    tools = [
        search_facilities_by_keyword_tool,
        get_facility_id_tool,
        list_metrics_for_facility_year_tool,
        get_metric_value_tool,
        calculate_percentage_tool,
        list_regions_tool,
        get_facilities_in_region_tool,
        get_random_metric_summary_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )

###############################################################################
#                                    CLI                                     #
###############################################################################

def main() -> None:
    """Run the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning + tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build + run agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Convert messages to plain strings to guarantee JSON serialisability
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()