import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the package is expected in the eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    get_vehicle_count,
    aggregate_vehicle_counts,
    get_fuel_share_percent,
    calculate_absolute_number_from_percentage,
    get_misc_metric,
    get_average_age,
)

###############################################################################
# Wrapper layer – expose each domain function as a *smolagents* Tool object
###############################################################################

@_tool
def list_business_units_tool() -> List[str]:
    """Return the names of all business-unit segments.

    Returns:
        A list of business-unit names, e.g., ["residential", "small-container"].
    """
    return list_business_units()


@_tool
def get_vehicle_count_tool(year: int, business_unit: str) -> int:
    """Retrieve the number of vehicles for *business_unit* in *year*.

    Args:
        year: Calendar year of interest, e.g., 2017.
        business_unit: Name of the business unit (e.g., "residential").

    Returns:
        The vehicle count as an integer.
    """
    return get_vehicle_count(year, business_unit)


@_tool
def aggregate_vehicle_counts_tool(year: int, business_units: Optional[List[str]] = None) -> int:
    """Sum vehicle counts for *year* across the provided list of business units.

    Args:
        year: Calendar year to aggregate (e.g., 2017).
        business_units: Optional list of business-unit names to include. If
            omitted (or None), all business units are included.

    Returns:
        Total fleet size (integer) for the specified parameters.
    """
    return aggregate_vehicle_counts(year, business_units)


@_tool
def get_fuel_share_percent_tool(year: int, fuel_type: str) -> float:
    """Return the fleet share (in percent) of *fuel_type* in *year*.

    Args:
        year: Calendar year (e.g., 2017).
        fuel_type: Fuel type name (e.g., "CNG").

    Returns:
        Percentage of the total fleet that uses the specified fuel.
    """
    return get_fuel_share_percent(year, fuel_type)


@_tool
def calculate_absolute_number_from_percentage_tool(percentage: float, absolute_total: int) -> int:
    """Translate *percentage* of *absolute_total* into a rounded absolute number.

    Args:
        percentage: Share expressed as a value between 0 and 100.
        absolute_total: Denominator for the calculation (e.g., total fleet size).

    Returns:
        Rounded absolute amount corresponding to the given percentage.
    """
    return calculate_absolute_number_from_percentage(percentage, absolute_total)

###############################################################################
# Decoy / auxiliary tools – not required for the optimal solution path
###############################################################################

@_tool
def get_misc_metric_tool(year: int, metric_name: str) -> float:
    """Fetch a miscellaneous metric (mostly irrelevant to this task).

    Args:
        year: Calendar year of the metric.
        metric_name: Metric identifier.

    Returns:
        Metric value as a float.
    """
    return get_misc_metric(year, metric_name)


@_tool
def get_average_age_tool(year: int, business_unit: str) -> float:
    """Return the average vehicle age for *business_unit* in *year*.

    Args:
        year: Calendar year (e.g., 2017).
        business_unit: Name of the business unit.

    Returns:
        Average vehicle age in years.
    """
    return get_average_age(year, business_unit)

# Collection of all exposed Tool objects
_EXPOSED_TOOLS = [
    list_business_units_tool,
    get_vehicle_count_tool,
    aggregate_vehicle_counts_tool,
    get_fuel_share_percent_tool,
    calculate_absolute_number_from_percentage_tool,
    # decoys
    get_misc_metric_tool,
    get_average_age_tool,
]

# ---------------------------------------------------------------------------
# Factory util – construct a ready-to-run ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure the smolagents *ToolCallingAgent*."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_EXPOSED_TOOLS,
        model=model,
        max_steps=20,       # generous; optimal path needs ~4 steps
        verbosity_level=20, # capture detailed reasoning for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – conforms to the spec laid out in task instructions
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser("Run the LLM agent on the CNG-fleet question")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI-compatible endpoint")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing full agent result including tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent
    agent_result = agent.run(system_prompt)

    # 4️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")
    Path(args.output_verbose).write_text(
        json.dumps({"output": agent_result.output, "messages": agent_result.messages}, default=str),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
