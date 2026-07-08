import argparse
import json
from pathlib import Path
from typing import Any, List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via 'pip install smolagents' before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific core functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_segment_id,
    get_metric_id,
    fetch_financial_value,
    calculate_percentage,
    list_segments,
    list_metrics,
    get_all_metrics_for_segment,
)

###############################################################################
#              ── Wrap core functions so the agent can call them ──           #
###############################################################################

@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Return the numeric id of a business segment.

    Args:
        segment_name: Human-readable name of the segment (e.g., "Theme Parks").

    Returns:
        Internal integer identifier for the requested segment.
    """
    return get_segment_id(segment_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Return the numeric id of a financial metric.

    Args:
        metric_name: Human-readable metric name (e.g., "revenue").

    Returns:
        Internal integer identifier for the requested metric.
    """
    return get_metric_id(metric_name)


@_make_tool
def fetch_financial_value_tool(year: int, segment_id: int, metric_id: int) -> float:  # noqa: D401, E501
    """Fetch the numeric value for a (year, segment, metric) triple.

    Args:
        year: Fiscal year of interest (e.g., 2014).
        segment_id: Internal segment identifier (use get_segment_id_tool).
        metric_id: Internal metric identifier (use get_metric_id_tool).

    Returns:
        The numeric value (in millions of USD) stored for the requested key.
    """
    return fetch_financial_value(year, segment_id, metric_id)


@_make_tool
def calculate_percentage_tool(
    numerator: float, denominator: float, round_to_whole: bool = True
) -> str:  # noqa: D401, E501
    """Compute *numerator ÷ denominator* as a percentage string.

    Args:
        numerator: The top value of the fraction.
        denominator: The bottom value of the fraction (must not be zero).
        round_to_whole: If True (default) round to the nearest whole %.

    Returns:
        Percentage formatted as a string with a trailing "%" sign.
    """
    return calculate_percentage(numerator, denominator, round_to_whole)


# ------------------------------ Exploratory tools ---------------------------

@_make_tool
def list_segments_tool() -> List[str]:  # noqa: D401
    """List all business segments present in the database.

    Returns:
        Alphabetically-sorted list of segment names.
    """
    return list_segments()


@_make_tool
def list_metrics_tool() -> List[str]:  # noqa: D401
    """List all financial metrics available in the database.

    Returns:
        Alphabetically-sorted list of metric names.
    """
    return list_metrics()


@_make_tool
def get_all_metrics_for_segment_tool(year: int, segment_name: str) -> Dict[str, float]:  # noqa: D401, E501
    """Return every metric/value pair reported for a segment in a given year.

    Args:
        year: Fiscal year of interest (e.g., 2014).
        segment_name: Human-readable segment name (e.g., "Theme Parks").

    Returns:
        A mapping {metric_name: value} for the requested segment-year.
    """
    return get_all_metrics_for_segment(year, segment_name)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to our financial tools."""

    tools = [
        get_segment_id_tool,
        get_metric_id_tool,
        fetch_financial_value_tool,
        calculate_percentage_tool,
        list_segments_tool,
        list_metrics_tool,
        get_all_metrics_for_segment_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,  # increase for debugging; harmless otherwise
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Utility: make ChatMessage objects JSON-serialisable for logging
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Best-effort conversion of smolagents ChatMessage objects to JSON-safe data."""
    serialised = []
    for m in messages:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        serialised.append({"role": role, "content": content}) if role is not None else serialised.append(str(m))
    return serialised


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the Theme-Parks financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # smolagents ≥0.2 returns an object with .output & .messages
    if isinstance(result, str):
        final_answer = result.strip()
        messages_dump: List[Any] = []
    else:
        final_answer = str(getattr(result, "output", "")).strip()
        messages_dump = getattr(result, "messages", [])

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    serialised_messages = _serialise_messages(messages_dump)
    Path(args.output_verbose).write_text(json.dumps({"answer": final_answer, "messages": serialised_messages}, indent=2))


if __name__ == "__main__":
    main()
