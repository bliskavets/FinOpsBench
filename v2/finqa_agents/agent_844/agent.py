import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_channels,
    get_channel_id,
    get_years_with_total_volume,
    get_total_volume,
    get_channel_volume,
    compute_ratio,
    compute_average,
    get_channel_volume_percentage,
)

###############################################################################
# Tool wrappers – expose each helper function to the LLM.  Every wrapper has  #
# a complete Google-style docstring so that *smolagents* can auto-generate     #
# the JSON schema required for function calling.                              #
###############################################################################

@_make_tool
def list_channels_tool() -> List[str]:
    """Return all trading-channel names available in the database.

    Returns:
        List[str]: A lexicographically sorted list such as ``["electronic", "floor", "hub", "offshore"]``.
    """
    return list_channels()


@_make_tool
def get_channel_id_tool(channel_name: str) -> int:
    """Translate a channel *name* into its internal numeric identifier.

    Args:
        channel_name (str): The human-readable channel name, e.g. ``"hub"``.

    Returns:
        int: The unique integer id that represents the requested channel inside the database schema.
    """
    return get_channel_id(channel_name)


@_make_tool
def get_years_with_total_volume_tool(start_year: int, end_year: int) -> List[int]:
    """List every year within a range that has *total-volume* data.

    Args:
        start_year (int): The first year in the inclusive range (e.g. 2008).
        end_year (int):   The last year in the inclusive range (e.g. 2010).

    Returns:
        List[int]: Sorted list of years for which total-volume data exists.
    """
    return get_years_with_total_volume(start_year, end_year)


@_make_tool
def get_total_volume_tool(year: int) -> float:
    """Return the total trading volume for *year*.

    Args:
        year (int): Calendar year of interest (e.g. 2009).

    Returns:
        float: Total volume executed that year (same units as stored in DB).
    """
    return get_total_volume(year)


@_make_tool
def get_channel_volume_tool(year: int, channel_id: int) -> float:
    """Return the absolute volume executed via a specific *channel* in *year*.

    Args:
        year (int): Calendar year (e.g. 2010).
        channel_id (int): Internal numeric id of the channel (see ``get_channel_id_tool``).

    Returns:
        float: Trading volume routed through the given channel during the year.
    """
    return get_channel_volume(year, channel_id)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, as_percent: bool = True) -> float:
    """Compute a ratio and optionally convert it to a percentage.

    Args:
        numerator (float): The numerator of the fraction.
        denominator (float): The denominator of the fraction (must be non-zero).
        as_percent (bool, optional): If *True*, multiply the ratio by 100. Defaults to ``True``.

    Returns:
        float: ``numerator / denominator`` (×100 if *as_percent*) rounded to one decimal place.
    """
    return compute_ratio(numerator, denominator, as_percent)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Return the arithmetic mean of *values*.

    Args:
        values (List[float]): Collection of numbers to average.

    Returns:
        float: Average rounded to one decimal place.
    """
    return compute_average(values)


@_make_tool
def get_channel_volume_percentage_tool(year: int, channel_name: str) -> float:
    """Convenience helper that returns a channel's share of yearly volume.

    Args:
        year (int): Calendar year (e.g. 2008).
        channel_name (str): Human-readable channel name (e.g. ``"hub"``).

    Returns:
        float: Percentage of total trading volume executed through the channel in that year, rounded to one decimal place.
    """
    return get_channel_volume_percentage(year, channel_name)


# ---------------------------------------------------------------------------
# Helper to instantiate the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to every domain tool.

    Args:
        model_name (str, optional): OpenAI chat-model identifier. Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str], optional): OpenAI API key. Defaults to ``None``.
        api_base (Optional[str], optional): Custom API base URL. Defaults to ``None``.

    Returns:
        ToolCallingAgent: Configured agent ready to solve the task.
    """
    tools = [
        list_channels_tool,
        get_channel_id_tool,
        get_years_with_total_volume_tool,
        get_total_volume_tool,
        get_channel_volume_tool,
        compute_ratio_tool,
        compute_average_tool,
        get_channel_volume_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=tools, model=model, max_steps=12, verbosity_level=20, return_full_result=True)
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the tool-calling agent and persist its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Execute the CME QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Store a verbose trace for debugging / evaluation purposes
    verbose_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
