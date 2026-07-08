import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific raw Python callables imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segment_codes,
    get_segment_full_name,
    list_metric_codes_for_segment,
    get_metric_description,
    list_years_for_segment_metric,
    get_metric_value,
    compute_arithmetic_mean,
    round_to_nearest_int,
    get_random_executive_comment,
)

# =============================================================================
# Helper – wrap raw callables into *smolagents* Tool objects
# =============================================================================

@make_tool
def list_segment_codes_tool() -> List[str]:
    """Return every business-segment short code stored in the DB.

    Returns:
        A list of 3-letter segment codes (e.g. ["AERO", "MFC", "MST", …]).
    """
    return list_segment_codes()


@make_tool
def get_segment_full_name_tool(segment_code: str) -> Optional[str]:
    """Return the long, human-readable name of a business segment.

    Args:
        segment_code: The short code identifying the segment (e.g. "MST").

    Returns:
        The full segment name (e.g. "Mission Systems & Training") or ``None``
        if the code does not exist.
    """
    return get_segment_full_name(segment_code)


@make_tool
def list_metric_codes_for_segment_tool(segment_code: str) -> List[str]:
    """List all metric identifiers that exist for *segment_code*.

    Args:
        segment_code: 3-letter code of the segment to inspect.

    Returns:
        A list of metric codes (e.g. ["NET_SALES", "OPER_PROF"]).
    """
    return list_metric_codes_for_segment(segment_code)


@make_tool
def get_metric_description_tool(metric_code: str) -> Optional[str]:
    """Return the textual description associated with *metric_code*.

    Args:
        metric_code: Identifier such as ``"OPER_PROF"``.

    Returns:
        A human-readable description string, or ``None`` if not found.
    """
    return get_metric_description(metric_code)


@make_tool
def list_years_for_segment_metric_tool(segment_code: str, metric_code: str) -> List[int]:
    """Return all fiscal years that have data for the chosen combination.

    Args:
        segment_code: Business-segment code (e.g. "MST").
        metric_code:  Metric identifier (e.g. "OPER_PROF").

    Returns:
        A list of fiscal-year integers (ascending order).
    """
    return list_years_for_segment_metric(segment_code, metric_code)


@make_tool
def get_metric_value_tool(segment_code: str, metric_code: str, fiscal_year: int) -> Optional[float]:
    """Retrieve a single numeric data-point from the financials table.

    Args:
        segment_code: Code of the business segment (e.g. "MST").
        metric_code:  Metric identifier (e.g. "OPER_PROF").
        fiscal_year:  Year of interest (e.g. 2012).

    Returns:
        The metric value (float) or ``None`` if the triple is absent.
    """
    return get_metric_value(segment_code, metric_code, fiscal_year)


@make_tool
def compute_arithmetic_mean_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of a list of floats.

    Args:
        values: Sequence of numeric values (must be non-empty).

    Returns:
        The average expressed as a float.
    """
    return compute_arithmetic_mean(values)


@make_tool
def round_to_nearest_int_tool(value: float) -> int:
    """Round *value* to the nearest whole integer.

    Args:
        value: Floating-point number to round.

    Returns:
        The rounded integer.
    """
    return round_to_nearest_int(value)


@make_tool
def get_random_executive_comment_tool(fiscal_year: int) -> str:
    """Return a random executive comment for *fiscal_year* (pure distraction).

    Args:
        fiscal_year: Year for which to fetch a comment.

    Returns:
        A free-text comment string (irrelevant to numeric answer-finding).
    """
    return get_random_executive_comment(fiscal_year)


# =============================================================================
# Build the ToolCallingAgent
# =============================================================================

def build_agent(model_name: str = "gpt-3.5-turbo-0613", *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our finance tools.

    Args:
        model_name:  OpenAI-compatible chat-model identifier.
        api_key:     API key for the chosen model (if required).
        api_base:    Optional base URL for self-hosted / proxy endpoints.

    Returns:
        A ready-to-run ``ToolCallingAgent``.
    """

    tool_set = [
        list_segment_codes_tool,
        get_segment_full_name_tool,
        list_metric_codes_for_segment_tool,
        get_metric_description_tool,
        list_years_for_segment_metric_tool,
        get_metric_value_tool,
        compute_arithmetic_mean_tool,
        round_to_nearest_int_tool,
        get_random_executive_comment_tool,  # purposeful distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_set,
        model=model,
        max_steps=12,          # a modest cap to avoid endless loops
        return_full_result=True,
        verbosity_level=20,    # emit tool-call traces for easier debugging
    )


# =============================================================================
# CLI entry-point
# =============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the MST financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = result.output.strip()
    Path(args.output).write_text(final_answer)

    # Save verbose trace
    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
