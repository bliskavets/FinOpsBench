import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *our* augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_reporting_dates,
    list_business_lines,
    get_vehicle_count,
    compute_ratio,
    get_average_age,
    list_metrics_for_business,
    get_co2_emissions,
)

# ---------------------------------------------------------------------------
# Wrap helpers as smolagents Tools (each docstring MUST describe all params)
# ---------------------------------------------------------------------------


@make_tool
def list_all_reporting_dates_tool() -> List[str]:
    """Return every distinct reporting date available in the database.

    Returns:
        list[str]: Dates in ISO ``YYYY-MM-DD`` format.
    """
    return list_all_reporting_dates()


@make_tool
def list_business_lines_tool() -> List[str]:
    """Return every business-line name recorded in the database.

    Returns:
        list[str]: Business-line names.
    """
    return list_business_lines()


@make_tool
def get_vehicle_count_tool(business_line: str, as_of_date: str) -> int:  # noqa: D401
    """Return the number of vehicles for *business_line* on *as_of_date*.

    Args:
        business_line (str): Exact business-line name (case-insensitive tolerated).
        as_of_date (str):    Reporting date in ISO ``YYYY-MM-DD`` format.

    Returns:
        int: Vehicle count (metric_type = ``num_vehicles``).
    """
    return get_vehicle_count(business_line, as_of_date)


@make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 1) -> str:  # noqa: D401
    """Compute ``numerator / denominator`` formatted to *decimals* places.

    Args:
        numerator (float):   Numerator value.
        denominator (float): Denominator value (must be non-zero).
        decimals (int, optional): Number of decimal places. Defaults to 1.

    Returns:
        str: Formatted ratio – trailing ``.0`` stripped when *decimals* is 1.
    """
    return compute_ratio(numerator, denominator, decimals)

# ---------------------------- Distractor tools -----------------------------


@make_tool
def get_average_age_tool(business_line: str, as_of_date: str) -> float:
    """Return the average vehicle age (years) – *distractor*.

    Args:
        business_line (str): Business-line name.
        as_of_date (str):    Reporting date (``YYYY-MM-DD``).

    Returns:
        float: Average vehicle age in years.
    """
    return get_average_age(business_line, as_of_date)


@make_tool
def list_metrics_for_business_tool(business_line: str, as_of_date: str) -> Dict[str, float]:
    """Return all metric types & values for the specified line and date.

    Args:
        business_line (str): Business-line name.
        as_of_date (str):    Reporting date (``YYYY-MM-DD``).

    Returns:
        dict[str, float]: Mapping from ``metric_type`` to ``metric_value``.
    """
    return list_metrics_for_business(business_line, as_of_date)


@make_tool
def get_co2_emissions_tool(business_line: str, as_of_date: str) -> float:
    """Return the CO₂ emissions metric (kg) – purely a distractor.

    Args:
        business_line (str): Business-line name.
        as_of_date (str):    Reporting date (``YYYY-MM-DD``).

    Returns:
        float: CO₂ emissions in kilograms.
    """
    return get_co2_emissions(business_line, as_of_date)

# ---------------------------------------------------------------------------
# Factory to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up with our toolset."""

    tool_objs: List[Tool] = [
        list_all_reporting_dates_tool,
        list_business_lines_tool,
        get_vehicle_count_tool,
        compute_ratio_tool,
        get_average_age_tool,
        list_metrics_for_business_tool,
        get_co2_emissions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,  # rich trace for debugging
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point (used by the evaluation harness)
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple runner
    """Run the agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    # Answer file – contains **only** the answer string
    Path(args.output).write_text(result.output.strip())

    # Verbose trace – ensure JSON serialisable
    verbose_payload: Dict[str, Any] = {
        "answer": result.output.strip(),
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":  # pragma: no cover
    main()
