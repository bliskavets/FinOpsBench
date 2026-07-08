import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – supplied in evaluation env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    get_segment_id,
    list_available_years_for_segment,
    get_segment_metric_value,
    list_business_lines_in_segment,
    get_line_metric_value,
    sum_line_metric_for_segment,
)

###############################################################################
# Wrapper helpers – expose each low-level python function as a smolagents Tool
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return the names of every business segment present in the database.

    Returns:
        A list of segment names, e.g. ``["Electronic Systems", "Aeronautics"]``.
    """

    return list_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Return the numeric *segment_id* that corresponds to ``segment_name``.

    Args:
        segment_name: The human-readable name of the business segment, e.g.
            ``"Electronic Systems"``.

    Returns:
        Internal integer identifier for the segment (primary key in the DB).
    """

    return get_segment_id(segment_name)


@_make_tool
def list_available_years_for_segment_tool(segment_name: str) -> List[int]:
    """List fiscal years for which **any** metric exists for ``segment_name``.

    Args:
        segment_name: Business-segment name such as ``"Electronic Systems"``.

    Returns:
        Sorted list of years, e.g. ``[2008, 2009, 2010]``.
    """

    return list_available_years_for_segment(segment_name)


@_make_tool
def get_segment_metric_value_tool(segment_name: str, year: int, metric_name: str) -> int:
    """Return a segment-level metric.

    Args:
        segment_name: Name of the business segment.
        year: Fiscal year of interest (e.g. ``2009``).
        metric_name: Metric to retrieve, such as ``"net_sales"`` or
            ``"operating_profit"``.

    Returns:
        Metric value expressed in USD millions.
    """

    return get_segment_metric_value(segment_name, year, metric_name)


@_make_tool
def list_business_lines_in_segment_tool(segment_name: str) -> List[str]:
    """Return business-line *codes* that belong to ``segment_name``.

    Args:
        segment_name: Name of the segment whose lines we want to inspect.

    Returns:
        List of business-line codes (strings), e.g. ``["MS2", "MFC", "GTL"]``.
    """

    return list_business_lines_in_segment(segment_name)


@_make_tool
def get_line_metric_value_tool(line_code: str, year: int, metric_name: str) -> int:
    """Return a metric for a specific business line.

    Args:
        line_code: Short code that identifies the line (e.g. ``"MFC"``).
        year: Fiscal year.
        metric_name: Metric name (e.g. ``"net_sales"``).

    Returns:
        Metric value in USD millions.
    """

    return get_line_metric_value(line_code, year, metric_name)


@_make_tool
def sum_line_metric_for_segment_tool(segment_name: str, year: int, metric_name: str) -> int:
    """Convenience helper – aggregate a metric across *all* lines in a segment.

    Args:
        segment_name: Business-segment name.
        year: Fiscal year.
        metric_name: Metric to sum (e.g. ``"net_sales"``).

    Returns:
        Sum of the metric for every line in the segment, in USD millions.
    """

    return sum_line_metric_for_segment(segment_name, year, metric_name)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* wired to the tools above."""

    tools = [
        list_segments_tool,
        get_segment_id_tool,
        list_available_years_for_segment_tool,
        get_segment_metric_value_tool,
        list_business_lines_in_segment_tool,
        get_line_metric_value_tool,
        sum_line_metric_for_segment_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # ample budget for this task
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the tool-enabled LLM agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File in which the final answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")

    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional override for OpenAI base URL")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolAgentResult

    final_answer = str(result.output).strip()
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
