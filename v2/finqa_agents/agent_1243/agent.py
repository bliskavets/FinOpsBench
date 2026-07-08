import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – available in the eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_years,
    get_latest_reporting_year,
    list_segments,
    list_membership_types,
    get_membership_count,
    get_total_membership_for_segment,
    calculate_percentage,
    get_random_historical_count,
)

###############################################################################
# Tool wrappers – these are the ONLY call-sites the LLM agent can invoke.
###############################################################################


@_make_tool
def list_reporting_years_tool() -> List[int]:
    """Return a sorted list of all distinct reporting years present.

    Returns:
        A sorted ``list`` of integer years for which membership data exists.
    """

    return list_reporting_years()


@_make_tool
def get_latest_reporting_year_tool() -> int:
    """Return the most recent reporting year present in the data.

    Returns:
        The maximum year (``int``) available in the dataset.
    """

    return get_latest_reporting_year()


@_make_tool
def list_segments_tool() -> List[str]:
    """List all product-segment names.

    Returns:
        A ``list`` of segment names such as ``"commercial_medical"``.
    """

    return list_segments()


@_make_tool
def list_membership_types_tool() -> List[str]:
    """List all membership-type categories available.

    Returns:
        A ``list`` of strings like ``"fully_insured"``, ``"aso"`` and ``"total"``.
    """

    return list_membership_types()


@_make_tool
def get_membership_count_tool(membership_type: str, segment: str, year: int) -> int:
    """Return the member count for a given combination.

    Args:
        membership_type: The membership-type label (e.g. ``"fully_insured"``).
        segment: The product segment (e.g. ``"commercial_medical"``).
        year: Fiscal/reporting year to query (e.g. ``2008``).

    Returns:
        The number of members (``int``) for the requested tuple.
    """

    return get_membership_count(membership_type, segment, year)


@_make_tool
def get_total_membership_for_segment_tool(segment: str, year: int) -> int:
    """Return the *total* membership count for a segment/year.

    Args:
        segment: The product segment name.
        year: The reporting year.

    Returns:
        Total membership count (``int``).
    """

    return get_total_membership_for_segment(segment, year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Compute a percentage and format it.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        precision: Number of decimal places to keep (default 2).

    Returns:
        Formatted percentage string, e.g. ``"54.65%"``.
    """

    return calculate_percentage(part, whole, precision)


# ––– Distraction tool ––––––––––––––––––––––––––––––––––––––––––––––––––––––––


@_make_tool
def get_random_historical_count_tool(membership_type: str) -> int:
    """Return an arbitrary historical membership count (mostly a decoy).

    Args:
        membership_type: The membership-type label for which to fetch a random
            historical value.

    Returns:
        A (possibly irrelevant) membership count as ``int``.
    """

    return get_random_historical_count(membership_type)


###############################################################################
# Helper to build the ToolCallingAgent object
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired up with all defined tools.

    Args:
        model_name: The chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the provider (if required).
        api_base: Alternative base URL for the API (optional).

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        list_reporting_years_tool,
        get_latest_reporting_year_tool,
        list_segments_tool,
        list_membership_types_tool,
        get_membership_count_tool,
        get_total_membership_for_segment_tool,
        calculate_percentage_tool,
        get_random_historical_count_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File in which the agent's final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing verbose agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via OpenAI")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "final_answer": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
