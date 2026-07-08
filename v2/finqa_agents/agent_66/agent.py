import argparse
import json
from pathlib import Path
from typing import List, Any, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency expected to be present in the evaluation container
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "The 'smolagents' package is required but is not available in the "
        "execution environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain specific logic lives in tools_augmented.py
# ---------------------------------------------------------------------------
import tools_augmented  # noqa: E402

###############################################################################
# Wrapper helpers
###############################################################################
# The built-in tool wrapper of *smolagents* (`_make_tool`) relies on the
# function docstring to automatically craft a JSON schema for arguments.  Some
# of the original functions inside *tools_augmented.py* do not list explicit
# parameter descriptions in their docstrings, which causes schema generation to
# fail.  To work around that limitation we expose thin wrapper functions that
# delegate to the underlying implementation but provide fully-specified Google-
# style docstrings so schema generation succeeds.
###############################################################################

# 1️⃣  Simple discovery helpers ------------------------------------------------

@_make_tool
def list_geographies_tool() -> List[str]:
    """Return the list of geography names stored in the system.

    Returns:
        A list of geography names (strings) recognised by the database.
    """
    return tools_augmented.list_geographies()


@_make_tool
def list_years_available_tool() -> List[int]:
    """Return all fiscal years for which door statistics exist.

    Returns:
        A list of fiscal years (integers).
    """
    return tools_augmented.list_years_available()


# 2️⃣  Core helpers -------------------------------------------------------------

@_make_tool
def get_geography_id_tool(name: str) -> int:
    """Return the numeric primary-key ID for a given geography name.

    Args:
        name: Case-insensitive geography name (e.g., "europe").

    Returns:
        Integer primary-key ID corresponding to *name*.
    """
    return tools_augmented.get_geography_id(name)


@_make_tool
def get_channels_for_geography_year_tool(geo_id: int, year: int) -> List[str]:
    """Return distribution channels that have door counts for *geo_id*/*year*.

    Args:
        geo_id: Numeric ID of the geography (see `get_geography_id_tool`).
        year:   Fiscal year of interest (e.g., 2011).

    Returns:
        List of channel names (strings) with recorded door counts.
    """
    return tools_augmented.get_channels_for_geography_year(geo_id, year)


@_make_tool
def get_doors_by_geography_channel_year_tool(
    geo_id: int, channel: str, year: int
) -> int:
    """Return door count for a specific geography/channel/year triple.

    Args:
        geo_id:  Numeric geography ID.
        channel: Channel name (e.g., "department_store").
        year:    Fiscal year.

    Returns:
        Door count (integer) for the specified parameters.
    """
    return tools_augmented.get_doors_by_geography_channel_year(geo_id, channel, year)


@_make_tool
def get_aggregate_doors_for_geography_year_tool(name: str, year: int) -> int:
    """Return pre-aggregated door count for *name* in *year*.

    Args:
        name: Geography name (case-insensitive), e.g., "europe".
        year: Fiscal year, e.g., 2011.

    Returns:
        Door count already aggregated across all channels.
    """
    return tools_augmented.get_aggregate_doors_for_geography_year(name, year)


@_make_tool
def get_total_doors_for_year_tool(year: int) -> int:
    """Return the total number of doors across all geographies for *year*.

    Args:
        year: Fiscal year (e.g., 2011).

    Returns:
        Total door count for the given fiscal year.
    """
    return tools_augmented.get_total_doors_for_year(year)


@_make_tool
def calculate_percentage_tool(part: int, whole: int) -> int:
    """Return *part* as a rounded integer percentage of *whole*.

    Args:
        part:  Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.

    Returns:
        Rounded integer percentage that *part* represents of *whole*.
    """
    return tools_augmented.calculate_percentage(part, whole)


# 3️⃣  Distractor helper (still exposed) ---------------------------------------

@_make_tool
def get_revenue_usd_tool(geography_name: str, year: int) -> float:
    """Return fabricated revenue (noise – not needed for answering the question).

    Args:
        geography_name: Geography name (e.g., "asia").
        year:           Fiscal year.

    Returns:
        Revenue figure in USD (float).
    """
    return tools_augmented.get_revenue_usd(geography_name, year)

###############################################################################
# Assemble all wrapper Tool objects into a single list
###############################################################################

_TOOL_OBJECTS = [
    list_geographies_tool,
    list_years_available_tool,
    get_geography_id_tool,
    get_channels_for_geography_year_tool,
    get_doors_by_geography_channel_year_tool,
    get_aggregate_doors_for_geography_year_tool,
    get_total_doors_for_year_tool,
    calculate_percentage_tool,
    get_revenue_usd_tool,
]

###############################################################################
# Factory helper to create a configured agent
###############################################################################

def _create_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired to all wrapped tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=12,          # generous yet bounded
        verbosity_level=0,     # keep stdout clean; reasoning captured separately
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the synthetic finance environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI-compatible endpoint")
    parser.add_argument("--api_key", default=None, help="API key for the chosen LLM provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM endpoint (if non-OpenAI)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent -------------------------------------------
    agent = _create_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist results -------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
