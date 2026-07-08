import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required for `agent.py` to run. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_active_segments,
    list_inactive_segments,
    get_owned_facilities_count_for_segment,
    get_total_facilities_count_for_segment,
    get_companywide_owned_facilities_active_only,
    get_companywide_total_facilities_active_only,
    get_companywide_total_facilities_including_inactive,
    get_companywide_owned_facilities_including_inactive,
)

###############################################################################
# Tool wrappers – decorated so *smolagents* can call them
###############################################################################


@_make_tool
def list_active_segments_tool() -> List[str]:
    """Return the names of all business segments that are currently *active*.

    Returns:
        A list of segment names flagged as active in the database.
    """
    return list_active_segments()


@_make_tool
def list_inactive_segments_tool() -> List[str]:
    """Return the names of segments that are *inactive* (excluded from KPIs).

    Returns:
        A list of segment names flagged as inactive in the database.
    """
    return list_inactive_segments()


@_make_tool
def get_owned_facilities_count_for_segment_tool(segment_name: str) -> int:
    """Return how many facilities are **owned** within a given segment.

    Args:
        segment_name: The *exact* name of the segment to query.

    Returns:
        Integer count of owned facilities for the specified segment.
    """
    return get_owned_facilities_count_for_segment(segment_name)


@_make_tool
def get_total_facilities_count_for_segment_tool(segment_name: str) -> int:
    """Return the **total** number of facilities (owned + leased) for a segment.

    Args:
        segment_name: The *exact* name of the segment to query.

    Returns:
        Integer count of all facilities (owned and leased) for the segment.
    """
    return get_total_facilities_count_for_segment(segment_name)


@_make_tool
def get_companywide_owned_facilities_active_only_tool() -> int:
    """Return the total number of *owned* facilities across *active* segments.

    Returns:
        Integer count of owned facilities across all active segments.
    """
    return get_companywide_owned_facilities_active_only()


@_make_tool
def get_companywide_total_facilities_active_only_tool() -> int:
    """Return the total number of facilities (owned + leased) across *active* segments.

    Returns:
        Integer count of all facilities across active segments.
    """
    return get_companywide_total_facilities_active_only()


# ----------------------------  Distractor tools  -----------------------------


@_make_tool
def get_companywide_total_facilities_including_inactive_tool() -> int:
    """Return the grand-total facilities count, *including inactive* segments.

    Returns:
        Integer count of facilities company-wide, active + inactive.
    """
    return get_companywide_total_facilities_including_inactive()


@_make_tool
def get_companywide_owned_facilities_including_inactive_tool() -> int:
    """Return the company-wide *owned* facilities, *including inactive* segments.

    Returns:
        Integer count of owned facilities company-wide, active + inactive.
    """
    return get_companywide_owned_facilities_including_inactive()


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 10,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_active_segments_tool,
        list_inactive_segments_tool,  # deliberate distraction
        get_owned_facilities_count_for_segment_tool,
        get_total_facilities_count_for_segment_tool,
        get_companywide_owned_facilities_active_only_tool,
        get_companywide_total_facilities_active_only_tool,
        get_companywide_total_facilities_including_inactive_tool,  # distraction
        get_companywide_owned_facilities_including_inactive_tool,  # distraction
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=max_steps,
        return_full_result=True,
        verbosity_level=20,  # capture tool calls & messages
    )


###############################################################################
# CLI entry-point – fulfils the spec from the task description
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Run the facilities-percentage QA agent."
    )
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the system prompt text file.",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="OpenAI model identifier.",
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed).")
    parser.add_argument(
        "--api_base", default=None, help="Custom API base URL (optional)."
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written."
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning & tool-call trace.",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
