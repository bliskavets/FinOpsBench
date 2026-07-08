import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents – lightweight tool-calling agent framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as e:  # pragma: no cover – the package is guaranteed present in the eval image
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "   pip install smolagents"
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helpers that actually talk to our sqlite DB (not exposed)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_region_id,
    list_child_regions,
    get_door_count,
    get_total_door_count,
    get_channel_sales,
    list_major_regions,
)

###############################################################################
# Wrap each low-level helper in a smolagents *tool* with a COMPLETE docstring
###############################################################################

@_tool
def get_region_id_tool(region_name: str) -> int:
    """Return the internal numeric identifier for a geographic region.

    Args:
        region_name: The human-readable name of the geographic region, e.g.   
            "Asia", "Europe", or "World".  The comparison is case-insensitive.

    Returns:
        An integer that uniquely identifies the region inside the database.  
        This identifier can subsequently be used with other tools that expect
        a `region_id` argument.
    """
    return get_region_id(region_name)


@_tool
def list_child_regions_tool(parent_region_id: int) -> List[tuple]:
    """List the *direct* children of a region.

    Args:
        parent_region_id: The numeric identifier of the parent region (as
            returned by `get_region_id_tool`).

    Returns:
        A list of tuples `(region_id, region_name)` sorted alphabetically by
        the region name.  If the supplied region is a *leaf* (i.e., it has no
        children) the function returns an empty list.
    """
    return list_child_regions(parent_region_id)


@_tool
def get_door_count_tool(region_id: int, as_of_date: str) -> int:
    """Return the wholesale door count for a region on a specific date.

    Args:
        region_id: Numeric identifier of the region (see `get_region_id_tool`).
        as_of_date: Snapshot date in the format "YYYY-MM-DD" (e.g., "2014-03-29").

    Returns:
        The number of wholesale "doors" (sales outlets) that existed for the
        specified region on the provided date.
    """
    return get_door_count(region_id, as_of_date)


@_tool
def get_total_door_count_tool(as_of_date: str) -> int:
    """Return the *world-wide* wholesale door count for the given date.

    Args:
        as_of_date: Snapshot date in the format "YYYY-MM-DD".

    Returns:
        The total number of wholesale doors across all regions for the given
        date (i.e., the count for the region "World").
    """
    return get_total_door_count(as_of_date)


# ---------------------------------------------------------------------------
# Two distraction / supplementary tools (not needed for the optimal solution)
# ---------------------------------------------------------------------------

@_tool
def get_channel_sales_tool(region_name: str, fiscal_year: str, channel: str) -> float:
    """Return sales dollars for a region / fiscal year / channel. (Distractor)

    Args:
        region_name: Human-readable region name (case-insensitive).
        fiscal_year: Fiscal year label, e.g. "2014".
        channel: Sales channel name such as "wholesale", "retail", or
            "e-commerce".

    Returns:
        Total sales amount in USD for the specified combination.  This
        information is *not* required to answer the core wholesale-door
        question – it merely adds realism and potential distraction.
    """
    return get_channel_sales(region_name, fiscal_year, channel)


@_tool
def list_major_regions_tool(as_of_date: str) -> List[str]:
    """List top-level geographic regions that have a snapshot on the date.

    Args:
        as_of_date: Snapshot date in the format "YYYY-MM-DD".

    Returns:
        A list of region names that are *direct* children of the root region
        ("World") and for which a door-count snapshot exists on the specified
        date.
    """
    return list_major_regions(as_of_date)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a `ToolCallingAgent` wired to our tools.

    Args:
        model_name: OpenAI chat-model identifier.  Use "mock" to run with the
            built-in `MockModel` (useful for CI where no internet is available).
        api_key: OpenAI API key.  If `None`, the library falls back to the
            `OPENAI_API_KEY` env variable.
        api_base: Optional override for the OpenAI base URL.

    Returns:
        A fully initialised `ToolCallingAgent` instance ready for `.run(...)`.
    """
    # Select model implementation ------------------------------------------------
    if model_name.lower() == "mock":  # pragma: no cover – CI / offline testing
        from smolagents.models import MockModel  # type: ignore
        model = MockModel()
    else:
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    # Register tool objects ------------------------------------------------------
    tools: List[Tool] = [
        get_region_id_tool,
        list_child_regions_tool,
        get_door_count_tool,
        get_total_door_count_tool,
        get_channel_sales_tool,   # distractor
        list_major_regions_tool,  # exploration helper
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point – matches benchmark contract
###############################################################################

def main() -> None:
    """Run the agent with the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the wholesale-doors QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM identifier for OpenAI chat completion")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional; can rely on env var)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (if routing via a proxy)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent --------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs --------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise verbose run-log ---------------------------------------------------
    def _to_json_serialisable(obj):
        try:
            json.dumps(obj)
            return obj
        except TypeError:
            return str(obj)

    verbose_payload = {
        "output": final_answer,
        "messages": [_to_json_serialisable(m) for m in getattr(result, "messages", [])],
        "tool_calls": _to_json_serialisable(getattr(result, "tool_calls", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
