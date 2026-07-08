import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – expected in eval environment
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (imported from augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_dates_for_channel,
    get_door_count,
    get_total_doors_for_channel,
    compute_percentage,
    # Decoys that are intentionally *not* needed for the optimal path
    get_total_doors_all_channels,
    get_latest_wholesale_total,
)

###############################################################################
# smolagents requires every exposed function to have a fully-fledged docstring
# containing *Args* / *Returns* sections.  Without them a JSON schema cannot
# be generated and the decorator will raise.
###############################################################################


@_make_tool
def list_reporting_dates_for_channel_tool(channel: str) -> List[str]:
    """Return every reporting date on which results exist for a channel.

    Args:
        channel: Distribution channel name (e.g. "wholesale", "retail").

    Returns:
        A list of ISO-formatted dates (YYYY-MM-DD) sorted in ascending order
        for which rows exist for the specified *channel* in the warehouse.
    """

    return list_reporting_dates_for_channel(channel)


@_make_tool
def get_door_count_tool(channel: str, geography: str, as_of: str) -> int:
    """Return the door count for a geography / channel on a given date.

    Args:
        channel: Distribution channel name (e.g. "wholesale").
        geography: Geography label (e.g. "united states and canada").
        as_of: Reporting date in ISO format (YYYY-MM-DD).

    Returns:
        Integer door count for the requested (channel, geography, date).
    """

    return get_door_count(channel, geography, as_of)


@_make_tool
def get_total_doors_for_channel_tool(channel: str, as_of: str) -> int:
    """Return total doors across all geographies for a channel / date.

    Args:
        channel: Distribution channel name (e.g. "wholesale").
        as_of: Reporting date in ISO format (YYYY-MM-DD).

    Returns:
        Total number of doors across *all* geographies for the given inputs.
    """

    return get_total_doors_for_channel(channel, as_of)


@_make_tool
def compute_percentage_tool(numerator: int, denominator: int, round_to_int: bool = True) -> str:
    """Convert two integers into a human-readable percentage string.

    Args:
        numerator: The part value.
        denominator: The whole value (must be non-zero).
        round_to_int: Whether to round to the nearest integer and append "%".

    Returns:
        Percentage formatted as a string – e.g. "49%" when *round_to_int* is
        True, or a raw float string when False.
    """

    return compute_percentage(numerator, denominator, round_to_int)


###############################################################################
# Extra / decoy tools – increase search space (not needed for the answer)
###############################################################################


@_make_tool
def get_total_doors_all_channels_tool(as_of: str) -> int:
    """Return total doors across EVERY channel / geography on a date.

    Args:
        as_of: Reporting date in ISO format.

    Returns:
        Aggregate door count for all channels and regions on *as_of* date.
    """

    return get_total_doors_all_channels(as_of)


@_make_tool
def get_latest_wholesale_total_tool() -> Tuple[str, int]:
    """Return the *most recent* wholesale total (date, total_doors).

    Returns:
        A tuple ``(date_str, total_doors)`` for the latest wholesale record.
    """

    return get_latest_wholesale_total()


###############################################################################
# Helper to assemble the LLM agent wired with these tools
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent with our toolset.

    Args:
        model_name: HF / OpenAI chat-model identifier.
        api_key: OpenAI API key (if required by backend).
        api_base: Alternative API base URL for on-prem deployments.

    Returns:
        Configured ``ToolCallingAgent`` instance ready for `.run(...)`.
    """

    tool_objs = [
        list_reporting_dates_for_channel_tool,
        get_door_count_tool,
        get_total_doors_for_channel_tool,
        compute_percentage_tool,
        # Decoys
        get_total_doors_all_channels_tool,
        get_latest_wholesale_total_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=20,  # capture reasoning trace for debugging
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM agent with the given system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the wholesale-doors QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will contain the agent's messages / tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Construct & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"output": result.output, "messages": result.messages}, indent=2, default=str)
    )


if __name__ == "__main__":
    main()
