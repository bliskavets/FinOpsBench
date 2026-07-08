import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – required in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "pip install smolagents before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions built on top of the *augmented* DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    list_facility_types,
    get_facility_breakdown,
    get_floor_space_for_segment_year,
    get_overall_floor_space,
    sum_floor_space,
)

# ---------------------------------------------------------------------------
# Wrap every helper with @tool so the LLM can invoke it programmatically
# ---------------------------------------------------------------------------


@_make_tool
def list_segments_tool() -> List[str]:
    """Return names of all business segments present in the database."""

    return list_segments()


@_make_tool
def list_facility_types_tool() -> List[str]:
    """Return the recognised facility-type categories (owned / leased / gov_owned)."""

    return list_facility_types()


@_make_tool
def get_facility_breakdown_tool(segment_name: str, fiscal_year: int) -> Dict[str, float]:  # type: ignore[override]
    """Return the floor-space split for *one* segment in *one* fiscal year.

    Args:
        segment_name: Business-segment name (case-insensitive).
        fiscal_year:  Four-digit fiscal year (e.g., 2013).

    Returns:
        Mapping from facility-type → square-feet-in-millions.
    """

    return get_facility_breakdown(segment_name, fiscal_year)


@_make_tool
def get_floor_space_for_segment_year_tool(segment_name: str, fiscal_year: int) -> float:  # noqa: E501
    """Return the *total* floor space (millions of sq-ft) for a segment in a year.

    Args:
        segment_name: Business-segment name (case-insensitive).
        fiscal_year:  Four-digit fiscal year (e.g., 2013).

    Returns:
        Total floor space in millions of square feet for the specified segment-year.
    """

    return get_floor_space_for_segment_year(segment_name, fiscal_year)


@_make_tool
def get_overall_floor_space_tool(fiscal_year: int) -> float:
    """Return the company-wide floor space (millions of sq-ft) for the given year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g., 2013).

    Returns:
        Aggregate floor space in millions of square feet across all segments.
    """

    return get_overall_floor_space(fiscal_year)


@_make_tool
def sum_floor_space_tool(values: List[float]) -> float:  # type: ignore[override]
    """Return the arithmetic sum of the provided *values*.

    Args:
        values: List of numeric values (e.g., [5.8, 2.7, 14.2]).

    Returns:
        The sum of the numbers as a float.
    """

    return sum_floor_space(values)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to the above tools."""

    tools = [
        list_segments_tool,
        list_facility_types_tool,
        get_facility_breakdown_tool,
        get_floor_space_for_segment_year_tool,
        get_overall_floor_space_tool,
        sum_floor_space_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Helper – make ChatMessage objects JSON-serialisable by converting to `str`
# ---------------------------------------------------------------------------

def _serialise_messages(raw_msgs: List[Any]) -> List[str]:
    """Convert a list of ChatMessage / pydantic objects to plain strings so that
    `json.dumps` does not fail."""

    return [str(m) for m in raw_msgs]


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Execute the floor-space QA agent.")
    parser.add_argument(
        "--system_prompt_file",
        required=True,
        help="Path to the plain-text file containing the system prompt.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the agent's concise answer will be stored.",
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will contain the agent's messages & tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text("utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": _serialise_messages(run_result.messages),
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer + "\n", encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()