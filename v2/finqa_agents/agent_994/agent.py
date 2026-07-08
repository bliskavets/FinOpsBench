import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the runner provides smolagents
    raise ImportError(
        "The `smolagents` package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain specific functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_index_id,
    get_yearly_value_for_company,
    get_yearly_value_for_index,
    calculate_roi,
    list_companies_by_sector,
    get_company_profile,
    average_index_value_over_period,
)

###############################################################################
# Tool wrappers – every function *must* have fully-typed signature so that    #
# smolagents can build a JSON schema for function-calling.                    #
###############################################################################

@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal identifier of a company.

    Args:
        company_name: Name of the company (case-insensitive).

    Returns:
        Integer ID of the company.
    """
    return get_company_id(company_name)


@_make_tool
def get_index_id_tool(index_name: str) -> int:
    """Return the internal identifier of a market index.

    Args:
        index_name: Name of the market index (case-insensitive).

    Returns:
        Integer ID of the market index.
    """
    return get_index_id(index_name)


@_make_tool
def get_yearly_value_for_company_tool(company_id: int, year: int) -> float:
    """Retrieve the $100-indexed value for a company in a given year.

    Args:
        company_id: Internal ID of the company.
        year: Calendar year of interest.

    Returns:
        Indexed value for the company in that year.
    """
    return get_yearly_value_for_company(company_id, year)


@_make_tool
def get_yearly_value_for_index_tool(index_id: int, year: int) -> float:
    """Retrieve the $100-indexed value for a market index in a given year.

    Args:
        index_id: Internal ID of the market index.
        year: Calendar year of interest.

    Returns:
        Indexed value for the market index in that year.
    """
    return get_yearly_value_for_index(index_id, year)


@_make_tool
def calculate_roi_tool(initial_value: float, final_value: float) -> float:
    """Calculate ROI percentage given initial and final values.

    Args:
        initial_value: Starting value of the investment.
        final_value:   Ending value of the investment.

    Returns:
        ROI percentage (e.g. 268.0 for 268%).
    """
    return calculate_roi(initial_value, final_value)


# --------------------------- supplementary tools --------------------------- #

@_make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:
    """List all companies operating within the specified sector.

    Args:
        sector: Business sector name (case-insensitive).

    Returns:
        List of company names in the sector.
    """
    return list_companies_by_sector(sector)


@_make_tool
def get_company_profile_tool(company_id: int) -> Tuple[str, str, str]:
    """Fetch profile information for a company.

    Args:
        company_id: Internal company ID.

    Returns:
        Tuple ``(name, sector, country)``.
    """
    return get_company_profile(company_id)


@_make_tool
def average_index_value_over_period_tool(entity_type: str, entity_id: int, start_year: int, end_year: int) -> float:
    """Compute the average indexed value for a company or index over a period.

    Args:
        entity_type: "company" or "index".
        entity_id:   Internal ID for the entity.
        start_year:  First year (inclusive).
        end_year:    Last year (inclusive).

    Returns:
        Arithmetic mean of indexed values across the years.
    """
    return average_index_value_over_period(entity_type, entity_id, start_year, end_year)


# ---------------------------------------------------------------------------
# Build ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up to the above tool wrappers."""

    tools = [
        get_company_id_tool,
        get_index_id_tool,
        get_yearly_value_for_company_tool,
        get_yearly_value_for_index_tool,
        calculate_roi_tool,
        list_companies_by_sector_tool,
        get_company_profile_tool,
        average_index_value_over_period_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=2,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the agent with a system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full agent trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or env var).")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL.")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    # Serialize reasoning trace (best-effort: convert messages to str)
    trace_payload = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()