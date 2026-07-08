import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as e:  # pragma: no cover – the evaluation environment is expected to have it
    raise ImportError(
        "The `smolagents` package is required to run this agent. Install it with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_asset_types,
    describe_asset_type,
    list_available_years,
    list_regions,
    get_asset_amount,
    get_total_assets_by_year_and_type,
    get_total_assets_by_year_type_region,
    top_countries_by_asset,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Wrap helper functions as *tools* for the agent.
# The docstrings **must** contain Args / Returns sections so that smolagents
# can derive JSON-schemas automatically.
# ---------------------------------------------------------------------------


@_make_tool
def list_asset_types_tool() -> List[str]:
    """Return all asset-type codes present in the database.

    Returns:
        A list of asset-type codes (e.g. ["conduit_assets", "mortgage_loans"]).
    """

    return list_asset_types()


@_make_tool
def describe_asset_type_tool(code: str) -> str:
    """Return the human-readable description for an asset-type code.

    Args:
        code: Asset-type code whose description is requested (e.g. "conduit_assets").

    Returns:
        A descriptive string explaining the asset-type.
    """

    return describe_asset_type(code)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return the calendar years for which *any* asset data exists.

    Returns:
        A sorted list of years (e.g. [2006, 2007, 2008, 2009]).
    """

    return list_available_years()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return distinct geographical regions represented in the data.

    Returns:
        A list of region names (e.g. ["europe", "north america"].)
    """

    return list_regions()


@_make_tool
def get_asset_amount_tool(country: str, year: int, asset_type_code: str) -> float:
    """Return the asset amount for a specific country / year / asset-type.

    Args:
        country: Country name (case-insensitive, e.g. "united states").
        year:    Calendar year (e.g. 2008).
        asset_type_code: Asset-type code (e.g. "conduit_assets").

    Returns:
        The amount expressed in **billions** of USD.
    """

    return get_asset_amount(country, year, asset_type_code)


@_make_tool
def get_total_assets_by_year_and_type_tool(year: int, asset_type_code: str) -> float:
    """Return the *total* amount across all countries for a given year & asset-type.

    Args:
        year: Calendar year (e.g. 2008).
        asset_type_code: Asset-type code (e.g. "conduit_assets").

    Returns:
        Aggregate amount in billions of USD.
    """

    return get_total_assets_by_year_and_type(year, asset_type_code)


@_make_tool
def get_total_assets_by_year_type_region_tool(year: int, asset_type_code: str, region: str) -> float:
    """Return the regional total for an asset-type (primarily a distraction tool).

    Args:
        year: Calendar year.
        asset_type_code: Asset-type code.
        region: Region name (e.g. "europe").

    Returns:
        Aggregate amount in billions of USD **within** the specified region.
    """

    return get_total_assets_by_year_type_region(year, asset_type_code, region)


@_make_tool
def top_countries_by_asset_tool(year: int, asset_type_code: str, top_n: int = 5) -> List[Tuple[str, float]]:
    """Return the top-N countries by amount for a particular asset-type & year.

    Args:
        year: Calendar year.
        asset_type_code: Asset-type code.
        top_n: Number of countries to return (default = 5).

    Returns:
        A list of (country, amount) tuples sorted by descending amount.
    """

    return top_countries_by_asset(year, asset_type_code, top_n)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> str:
    """Compute and format the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer value.
        old_value: The original / comparison value.

    Returns:
        A percentage string with one decimal place and a trailing '%', e.g. "-16.8%".
    """

    return calculate_percentage_change(new_value, old_value)


# ---------------------------------------------------------------------------
# Helper to construct the agent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired up with all public tools.

    Args:
        model_name:  Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key:     API key for the provider (if required by the environment).
        api_base:    Base URL for the provider (optional).

    Returns:
        An initialised ToolCallingAgent ready to solve the task.
    """

    tool_objects = [
        list_asset_types_tool,
        describe_asset_type_tool,
        list_available_years_tool,
        list_regions_tool,
        get_asset_amount_tool,
        get_total_assets_by_year_and_type_tool,
        get_total_assets_by_year_type_region_tool,
        top_countries_by_asset_tool,
        calculate_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # generous budget for reasoning steps
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    """Run the agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the conduit-assets QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider (if needed)")
    parser.add_argument("--output", required=True, help="Where to write the agent’s final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with agent reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    full_result = agent.run(system_prompt)
    final_answer = full_result.output if hasattr(full_result, "output") else str(full_result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())

    verbose_trace = {
        "final_answer": final_answer,
        "messages": getattr(full_result, "messages", []),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_trace, default=str, indent=2))


if __name__ == "__main__":
    main()