import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (provided by the evaluation environment)                
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in the eval env
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific back-end functions (imported from our augmented toolset)   
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_regions,
    list_business_lines,
    list_fiscal_years,
    get_vehicle_count_by_region_and_year,
    sum_vehicle_counts_across_regions,
    compute_ratio,
    get_average_vehicle_age,   # intentionally distracting
    get_most_recent_year,      # intentionally distracting
)

###############################################################################
# Tool wrappers – each docstring must enumerate *all* parameters explicitly   #
###############################################################################

@_make_tool
def list_regions_tool() -> List[str]:
    """Return every geographical region stored in the database.

    Args:
        None
    Returns:
        List[str]: A list of region names (e.g., ["North", "South", ...]).
    """
    return list_regions()


@_make_tool
def list_business_lines_tool() -> List[str]:
    """Return the available business-line identifiers.

    Args:
        None
    Returns:
        List[str]: Business lines such as ["residential", "large-container"].
    """
    return list_business_lines()


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal years that exist in the dataset.

    Args:
        None
    Returns:
        List[int]: A sorted list of fiscal years (e.g., [2015, 2016, 2017]).
    """
    return list_fiscal_years()


@_make_tool
def get_vehicle_count_by_region_and_year_tool(
    business_line: str,
    region: str,
    year: int,
) -> int:
    """Fetch vehicle count for the specified (business_line, region, year).

    Args:
        business_line (str): The business line of interest, e.g. "residential".
        region (str):        The geographical region name, e.g. "North".
        year (int):          Fiscal year, e.g. 2017.
    Returns:
        int: The number of vehicles in that slice of the data.
    """
    return get_vehicle_count_by_region_and_year(business_line, region, year)


@_make_tool
def sum_vehicle_counts_across_regions_tool(business_line: str, year: int) -> int:
    """Aggregate vehicle counts across *all* regions for a given line/year.

    Args:
        business_line (str): Business line identifier (e.g., "large-container").
        year (int):          Fiscal year (e.g., 2017).
    Returns:
        int: Total vehicle count after summing all regions.
    """
    return sum_vehicle_counts_across_regions(business_line, year)


@_make_tool
def compute_ratio_tool(numerator: int, denominator: int, ndigits: int = 2) -> float:
    """Compute and round a ratio.

    Args:
        numerator (int):   The value to appear in the numerator.
        denominator (int): The value to appear in the denominator.
        ndigits (int):     Number of decimal places to round to (default 2).
    Returns:
        float: Rounded result of numerator / denominator.
    """
    return compute_ratio(numerator, denominator, ndigits)

###############################################################################
# Supplementary / distraction tools – not required for solving the task      #
###############################################################################

@_make_tool
def get_average_vehicle_age_tool(business_line: str, year: int) -> float:
    """Return the mean vehicle age for a business line in a given year.

    Args:
        business_line (str): Business line, e.g., "residential".
        year (int):          Fiscal year.
    Returns:
        float: Average vehicle age in years.
    """
    return get_average_vehicle_age(business_line, year)


@_make_tool
def get_most_recent_year_tool() -> int:
    """Return the latest fiscal year present in the dataset.

    Args:
        None
    Returns:
        int: The most recent fiscal year, e.g., 2018.
    """
    return get_most_recent_year()

###############################################################################
# Helper to build an agent wired to the above tools                           #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent that can invoke our toolset.

    Args:
        model_name (str): Name of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Alternate API base URL.
    Returns:
        ToolCallingAgent: Configured agent ready to be prompted.
    """

    tool_objects = [
        list_regions_tool,
        list_business_lines_tool,
        list_fiscal_years_tool,
        get_vehicle_count_by_region_and_year_tool,
        sum_vehicle_counts_across_regions_tool,
        compute_ratio_tool,
        # distraction tools
        get_average_vehicle_age_tool,
        get_most_recent_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the given system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if using a proxy)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Save verbose trace for debugging – convert messages to serialisable form
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
