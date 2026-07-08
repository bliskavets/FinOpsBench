import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# smolagents imports (available in eval environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package must be installed in the execution "
        "environment.  Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    get_company_berths,
    list_regions,
    get_region_berths,
    get_total_global_berths,
    compute_percentage,
    get_average_company_berths,
)

###############################################################################
# Tool wrappers – every public function is wrapped with @tool so the agent   #
# can call it.  Each docstring MUST list *all* parameters under an "Args:"    #
# section; otherwise smolagents raises a DocstringParsingException.           #
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of cruise-line names.

    Returns:
        List[str]: Alphabetically sorted company names available in the DB.
    """
    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Resolve the internal identifier of a cruise company.

    Args:
        company_name (str): Exact (case-insensitive) name of the cruise line.

    Returns:
        Optional[int]: Numeric *company_id* if the company exists, else None.
    """
    return get_company_id(company_name)


@_make_tool
def get_company_berths_tool(company_id: int, year: int) -> int:
    """Retrieve the berth capacity for a specific cruise company.

    Args:
        company_id (int): Numeric identifier obtained via get_company_id_tool.
        year (int): Calendar year (e.g. 2013).

    Returns:
        int: Number of berths owned/operated by the company that year.
    """
    return get_company_berths(company_id, year)


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the list of geographical regions tracked in the dataset.

    Returns:
        List[str]: Region names (e.g. "North America", "Europe", ...).
    """
    return list_regions()


@_make_tool
def get_region_berths_tool(region_name: str, year: int) -> int:
    """Retrieve berth count attributed to a region in a particular year.

    Args:
        region_name (str): Name of the geographical region (case-insensitive).
        year (int): Calendar year.

    Returns:
        int: Berth count for the region/year pair; 0 if not found.
    """
    return get_region_berths(region_name, year)


@_make_tool
def get_total_global_berths_tool(year: int) -> int:
    """Return the worldwide weighted-average berth total for a year.

    Args:
        year (int): Calendar year (e.g. 2013).

    Returns:
        int: Sum of berths across all regions for the specified year.
    """
    return get_total_global_berths(year)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> float:
    """Compute *part* as a percentage of *whole*.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value.

    Returns:
        float: Percentage in the 0–100 range (0.0 if *whole* is zero).
    """
    return compute_percentage(part, whole)


@_make_tool
def get_average_company_berths_tool(year: int) -> float:
    """Return the mean berth count across all cruise lines for a year.

    (This is usually irrelevant for the main task but included as a decoy.)

    Args:
        year (int): Calendar year.

    Returns:
        float: Average berth count for the specified year.
    """
    return get_average_company_berths(year)

###############################################################################
# Helper – construct the ToolCallingAgent                                   #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent configured with all cruise-industry tools."""

    tool_registry = [
        list_companies_tool,
        get_company_id_tool,
        get_company_berths_tool,
        list_regions_tool,
        get_region_berths_tool,
        get_total_global_berths_tool,
        compute_percentage_tool,
        get_average_company_berths_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# Main CLI – run the agent and save outputs                                  #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point for executing the agent from the command line."""

    parser = argparse.ArgumentParser(description="Run the cruise-industry QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's concise answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env override)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # Prepare verbose payload (ensure serialisable)
    verbose_payload: dict[str, Any] = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
