import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool  # decorator that converts a python fn to a Tool object

# ---------------------------------------------------------------------------
# Import domain-specific primitive helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_available_regions_for_segment_year,
    get_segment_region_net_sales,
    get_company_total_net_sales,
    calculate_percentage,
    # --- decoy helpers -----------------------------------------------------
    get_segment_category,
    get_total_sales_for_region,
)

# ===========================================================================
# Wrap every primitive helper with the @tool decorator so the LLM can call it
# ===========================================================================


@tool
def list_regions_for_segment_year(segment_name: str, fiscal_year: int) -> List[str]:
    """Return the geographic regions that have *regional* net-sales data for a
    given reporting segment and fiscal year.

    Args:
        segment_name: Human-readable name of the business segment
            (e.g. "Food and Ingredients").
        fiscal_year: Four-digit fiscal year (e.g. 2005).

    Returns:
        A list of region strings such as ["Americas", "EMEA", "APAC"].
    """
    return get_available_regions_for_segment_year(segment_name, fiscal_year)


@tool
def fetch_segment_region_sales(segment_name: str, fiscal_year: int, region: str) -> int:
    """Fetch the net-sales figure for one *segment / year / region* tuple.

    Args:
        segment_name: Reporting-segment name (case-insensitive).
        fiscal_year: Fiscal year of interest (e.g. 2005).
        region: Geographic region label returned by
            ``list_regions_for_segment_year`` (e.g. "EMEA").

    Returns:
        Net-sales expressed in **millions of USD** as an integer.
    """
    return get_segment_region_net_sales(segment_name, fiscal_year, region)


@tool
def fetch_company_total_sales(fiscal_year: int) -> int:
    """Retrieve company-wide *total* net-sales for the specified year.

    Args:
        fiscal_year: Fiscal year (e.g. 2005).

    Returns:
        Total net-sales in millions of USD as an integer.
    """
    return get_company_total_net_sales(fiscal_year)


@tool
def compute_percentage(part: int, whole: int, decimals: int = 0) -> str:
    """Calculate the percentage representation of ``part / whole``.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        decimals: Number of decimal places to round to (defaults to 0).

    Returns:
        Percentage string suffixed by "%", e.g. "26%" or "26.3%".
    """
    return calculate_percentage(part, whole, decimals)


# --- Extra / distraction tools --------------------------------------------


@tool
def fetch_segment_category(segment_name: str) -> str:
    """Return the business-category label (core / support / etc.) assigned to a
    reporting segment.

    Args:
        segment_name: Name of the segment whose category is requested.

    Returns:
        Category string.
    """
    return get_segment_category(segment_name)


@tool
def fetch_total_sales_for_region(region: str, fiscal_year: int) -> int:
    """Aggregate net-sales across *all* segments for a single region & year.

    Args:
        region: Geographic region label (e.g. "APAC").
        fiscal_year: Fiscal year (e.g. 2005).

    Returns:
        Aggregate net-sales in millions of USD.
    """
    return get_total_sales_for_region(region, fiscal_year)


# ---------------------------------------------------------------------------
# Helper – instantiate the ToolCallingAgent wired with our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tool_objects = [
        list_regions_for_segment_year,
        fetch_segment_region_sales,
        fetch_company_total_sales,
        compute_percentage,
        # decoys
        fetch_segment_category,
        fetch_total_sales_for_region,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning trace in verbose output
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401, D403
    """Run the agent with the supplied system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute LLM agent to answer the finance question with tool calls.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
