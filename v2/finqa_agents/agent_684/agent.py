import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_regions,
    get_region_id,
    get_monthly_industrial_packaging_sales,
    get_total_industrial_packaging_sales,
    list_years_with_total_sales,
    get_region_yearly_industrial_packaging_sales,
    get_other_segment_sales,
)

###############################################################################
#                     Wrap low-level fns → smolagents tools                  #
###############################################################################

@_tool
def list_all_regions_tool() -> List[str]:
    """Return every geographic region for which Industrial Packaging sales data exist.

    Returns:
        A list of region names (strings).
    """
    return list_all_regions()


@_tool
def get_region_id_tool(region_name: str) -> int:
    """Resolve a region name into its internal numeric identifier.

    Args:
        region_name: The human-readable region name (case-insensitive), e.g. "North America".

    Returns:
        The integer *region_id* used internally by the database.
    """
    return get_region_id(region_name)


@_tool
def get_monthly_industrial_packaging_sales_tool(year: int, region_id: int) -> List[float]:
    """Return the 12 monthly Industrial Packaging sales numbers for a region.

    Args:
        year: Fiscal year of interest (e.g. 2013).
        region_id: Internal numeric identifier of the region (obtain via ``get_region_id_tool``).

    Returns:
        A list with 12 floats representing monthly sales (in millions of USD), ordered Jan→Dec.
    """
    return get_monthly_industrial_packaging_sales(year, region_id)


@_tool
def get_total_industrial_packaging_sales_tool(year: int) -> float:
    """Return total Industrial Packaging net sales for the specified year.

    Args:
        year: Fiscal year (e.g. 2013).

    Returns:
        Total Industrial Packaging sales expressed in **billions** of USD.
    """
    return get_total_industrial_packaging_sales(year)


@_tool
def list_years_with_total_sales_tool() -> List[int]:
    """List the fiscal years for which total Industrial Packaging sales are recorded.

    Returns:
        A list of integer years (e.g. [2011, 2012, 2013, 2014]).
    """
    return list_years_with_total_sales()


@_tool
def get_region_yearly_industrial_packaging_sales_tool(year: int, region_id: int) -> float:
    """Return a region's Industrial Packaging sales for an entire year.

    Args:
        year: Fiscal year (e.g. 2013).
        region_id: Internal numeric identifier of the region.

    Returns:
        Yearly Industrial Packaging sales for that region (billions of USD).
    """
    return get_region_yearly_industrial_packaging_sales(year, region_id)


@_tool  # decoy – not required for the optimal solution
def get_other_segment_sales_tool(year: int, segment: str) -> float:
    """Return sales for another business segment (unrelated to the main task).

    Args:
        year: Fiscal year (e.g. 2013).
        segment: Name of the business segment (e.g. "Consumer Packaging").

    Returns:
        Segment sales in billions of USD.
    """
    return get_other_segment_sales(year, segment)

###############################################################################
#                         Build the LLM-powered agent                        #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all available tools.

    Args:
        model_name: OpenAI chat model name (e.g. "gpt-3.5-turbo-0613").
        api_key:    OpenAI API key.
        api_base:   Optional custom API base URL.

    Returns:
        An initialised ``ToolCallingAgent`` instance.
    """

    tool_set: List[Tool] = [
        list_all_regions_tool,
        get_region_id_tool,
        get_monthly_industrial_packaging_sales_tool,
        get_total_industrial_packaging_sales_tool,
        list_years_with_total_sales_tool,
        get_region_yearly_industrial_packaging_sales_tool,
        get_other_segment_sales_tool,  # intentionally included as distraction
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_set,
        model=llm,
        max_steps=12,
        verbosity_level=1,  # keep stdout noise minimal
        return_full_result=True,
    )

###############################################################################
#                              CLI entry-point                               #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the Industrial-Packaging QA agent and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the Industrial-Packaging QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can also be set via env var)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
