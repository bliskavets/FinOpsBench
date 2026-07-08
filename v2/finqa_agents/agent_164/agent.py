import argparse
import json
from pathlib import Path
from typing import List, Tuple, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation infra provides the pkg
    raise ImportError(
        "The 'smolagents' package is required for agent.py to run.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    list_metrics,
    list_years_for_segment_metric,
    fetch_metric_value,
    convert_value_to_reporting_units,
    compute_arithmetic_mean,
    # distraction / supplementary helpers
    fetch_quarterly_backlog,
    list_all_metrics_for_segment,
)

# ---------------------------------------------------------------------------
# Wrap Python helpers with smolagents-compatible Tool objects
# Each docstring MUST specify Args / Returns so that JSON schema can be derived
# ---------------------------------------------------------------------------


@_tool
def list_business_segments_tool() -> List[str]:
    """Return the short names of all Lockheed Martin business segments.

    Returns:
        A list of business-segment identifiers such as ["AERO", "MFC", "RMS"].
    """
    return list_business_segments()


@_tool
def list_metrics_tool() -> List[str]:
    """Return the names of all financial metrics defined in the database.

    Returns:
        A list of metric names (e.g., ["net_sales", "backlog_year_end", ...]).
    """
    return list_metrics()


@_tool
def list_years_for_segment_metric_tool(segment: str, metric: str) -> List[int]:
    """Return the fiscal years for which *segment* has data for *metric*.

    Args:
        segment: Business-segment short name (e.g., "MFC").
        metric:  Financial-metric name (e.g., "backlog_year_end").

    Returns:
        A list of 4-digit fiscal years in ascending order.
    """
    return list_years_for_segment_metric(segment, metric)


@_tool
def fetch_metric_value_tool(segment: str, metric: str, year: int) -> Tuple[int, str]:
    """Fetch the (*value*, *unit*) tuple for the given segment / metric / year.

    Args:
        segment: Business-segment short name (e.g., "MFC").
        metric:  Financial-metric name (e.g., "backlog_year_end").
        year:    4-digit fiscal year (e.g., 2013).

    Returns:
        A tuple ``(value, unit)`` where *value* is an int and *unit* is a
        string such as "USD_MILLIONS" or "USD_THOUSANDS".
    """
    return fetch_metric_value(segment, metric, year)


@_tool
def convert_value_to_reporting_units_tool(value: int, unit: str) -> int:
    """Convert *value* from its storage *unit* to the MD&A reporting units.

    Args:
        value: Raw monetary value pulled from the database.
        unit:  Unit string returned together with the value
                (e.g., "USD_MILLIONS", "USD_THOUSANDS").

    Returns:
        The integer amount converted to the presentation convention used in the
        narrative (i.e., multiply millions by 10; thousands divided by 100).
    """
    return convert_value_to_reporting_units(value, unit)


@_tool
def compute_arithmetic_mean_tool(numbers: List[int]) -> int:
    """Compute the integer arithmetic mean of *numbers*.

    Args:
        numbers: List of integers to average.

    Returns:
        The floor of the arithmetic mean of the provided numbers.
    """
    return compute_arithmetic_mean(numbers)

# ---------------------------------------------------------------------------
# Distraction / supplementary tools – not required for optimal plan
# ---------------------------------------------------------------------------


@_tool
def fetch_quarterly_backlog_tool(segment: str, year: int, quarter: str) -> Tuple[int, str]:
    """Return backlog for *segment* at the end of a quarter (Q1–Q4).

    Args:
        segment: Business-segment short name.
        year:    Fiscal year (e.g., 2012).
        quarter: Quarter designator – one of "Q1", "Q2", "Q3", "Q4" (case-insensitive).

    Returns:
        (*value*, *unit*) as with ``fetch_metric_value_tool``.
    """
    return fetch_quarterly_backlog(segment, year, quarter)


@_tool
def list_all_metrics_for_segment_tool(segment: str) -> Any:
    """Return a mapping ``{metric_name → [years]}`` for which *segment* has data.

    Args:
        segment: Business-segment short name.

    Returns:
        A potentially very large dictionary whose keys are metric names and
        whose values are lists of fiscal years.  Mainly provided as noise.
    """
    return list_all_metrics_for_segment(segment)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the wrapped tools.

    Args:
        model_name: OpenAI / compatible chat-model identifier.
        api_key:    API key for the model provider (passed through).
        api_base:   Optional custom base URL for the model provider.

    Returns:
        A configured ``ToolCallingAgent`` ready for execution.
    """

    tools = [
        list_business_segments_tool,
        list_metrics_tool,
        list_years_for_segment_metric_tool,
        fetch_metric_value_tool,
        convert_value_to_reporting_units_tool,
        compute_arithmetic_mean_tool,
        # distraction helpers
        fetch_quarterly_backlog_tool,
        list_all_metrics_for_segment_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store agent reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Construct and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # ``result`` is smolagents.AgentResult (because return_full_result=True)
    answer_str = result.output.strip()
    verbose_payload = {
        "answer": answer_str,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
