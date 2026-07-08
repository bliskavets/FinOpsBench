import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluator is expected to supply it
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    list_all_regions,
    get_total_sales_for_segment,
    get_segment_region_sales,
    get_operating_profit,
    get_total_sales_for_region,
)

# ---------------------------------------------------------------------------
# Wrap primitives as *tools* so the agent can invoke them via function-calling
# ---------------------------------------------------------------------------
@_tool
def list_all_segments_tool() -> List[str]:
    """Return a list with the names of all business segments in the database."""
    return list_all_segments()


@_tool
def list_all_regions_tool() -> List[str]:
    """Return a list of geographic region names present in the database."""
    return list_all_regions()


@_tool
def get_total_sales_for_segment_tool(segment_name: str, year: int) -> float:
    """Return total net sales (USD millions) for a *segment* in a *year*.

    Args:
        segment_name: Human-readable segment name, e.g. "Consumer Packaging".
        year: Four-digit fiscal year, e.g. 2015.
    Returns:
        Net sales expressed in millions of USD for the specified segment & year.
    """
    return get_total_sales_for_segment(segment_name, year)


@_tool
def get_segment_region_sales_tool(segment_name: str, region_name: str, year: int) -> float:
    """Return net sales (USD millions) for *segment* inside a *region* in a *year*.

    Args:
        segment_name: Segment name, e.g. "Consumer Packaging".
        region_name: Region name, e.g. "North America".
        year: Fiscal year (4-digit).
    Returns:
        Net sales in millions of USD for that (segment, region, year) triple.
    """
    return get_segment_region_sales(segment_name, region_name, year)


# The next two tools are intentionally non-essential but exposed for realism
@_tool
def get_operating_profit_tool(segment_name: str, year: int) -> float:
    """Return operating profit (USD millions) for the given segment & year.

    Args:
        segment_name: Segment whose profit we seek.
        year: Fiscal year.
    Returns:
        Operating profit (millions USD).
    """
    return get_operating_profit(segment_name, year)


@_tool
def get_total_sales_for_region_tool(region_name: str, year: int) -> float:
    """Return total sales (across all segments) for a *region* in a *year*.

    Args:
        region_name: Region of interest, e.g. "Europe".
        year: Fiscal year.
    Returns:
        Aggregate sales (millions USD) for that region & year.
    """
    return get_total_sales_for_region(region_name, year)


# ---------------------------------------------------------------------------
# Helper that assembles the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a smolagents ToolCallingAgent wired to our tools."""

    tools = [
        list_all_segments_tool,
        list_all_regions_tool,
        get_total_sales_for_segment_tool,
        get_segment_region_sales_tool,
        get_operating_profit_tool,
        get_total_sales_for_region_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture reasoning & tool calls
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the autonomous financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool usage")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if using alt endpoint)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # FinalResult when return_full_result=True
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Save verbose JSON including messages for debugging
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()