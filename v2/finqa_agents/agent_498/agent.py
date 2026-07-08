import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError("The 'smolagents' package must be installed: pip install smolagents") from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset -------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_financial_amount,
    diff,
    percent,
    percent_change,
    list_all_segments,
    list_metrics_for_segment,
    average_metric_across_segments,
)

###############################################################################
# Tool wrappers – each Python function is exposed to the LLM agent            #
###############################################################################


@make_tool
def fetch_financial_amount_tool(segment_name: str, metric_name: str, year: int) -> float:
    """Retrieve the numeric amount for a <segment, metric, year> triple.

    Args:
        segment_name: Name of the business segment (e.g. "IS&GS").
        metric_name:  Name of the financial metric (e.g. "net_sales").
        year:         Fiscal year of interest (e.g. 2013).

    Returns:
        The requested amount as a float (dollars in millions).
    """
    return fetch_financial_amount(segment_name, metric_name, year)


@make_tool
def diff_tool(new_value: float, old_value: float) -> float:
    """Return *new_value − old_value*.

    Args:
        new_value: The more recent value.
        old_value: The baseline value.

    Returns:
        The arithmetic difference between the two values.
    """
    return diff(new_value, old_value)


@make_tool
def percent_tool(part: float, whole: float) -> float:
    """Compute a percentage.

    Args:
        part:  Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.

    Returns:
        (part / whole) * 100.0
    """
    return percent(part, whole)


@make_tool
def percent_change_tool(
    segment_name: str,
    metric_name: str,
    start_year: int,
    end_year: int,
    decimal_places: int = 1,
) -> str:
    """Convenience wrapper that returns the percent change for a metric.

    Args:
        segment_name: Business segment name (e.g. "IS&GS").
        metric_name:  Financial metric (e.g. "net_sales").
        start_year:   Baseline year.
        end_year:     Comparison year.
        decimal_places: Number of decimal places for formatting (default 1).

    Returns:
        Formatted percent-change string with a percent sign, e.g. "-5.4%".
    """
    return percent_change(segment_name, metric_name, start_year, end_year, decimal_places)


@make_tool
def list_all_segments_tool() -> List[str]:
    """List all business segment names stored in the database.

    Returns:
        A list of segment names sorted alphabetically.
    """
    return list_all_segments()


@make_tool
def list_metrics_for_segment_tool(segment_name: str) -> List[str]:
    """List metric names that exist for a given segment.

    Args:
        segment_name: Name of the business segment.

    Returns:
        A list of metric names for which the segment has at least one entry.
    """
    return list_metrics_for_segment(segment_name)


@make_tool
def average_metric_across_segments_tool(metric_name: str, year: int) -> float:
    """Return the average value of a metric across all segments for a year.

    Args:
        metric_name: Financial metric name.
        year:        Fiscal year.

    Returns:
        The average amount (float). Mainly a distraction tool.
    """
    return average_metric_across_segments(metric_name, year)


###############################################################################
# Helper to build the agent instance wired with the above tools               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent bound to our tool wrappers.

    Args:
        model_name:  Chat model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key:     API key for the model provider.
        api_base:    Optional non-default API base URL.

    Returns:
        A configured ToolCallingAgent instance.
    """
    tool_registry = [
        fetch_financial_amount_tool,
        diff_tool,
        percent_tool,
        percent_change_tool,
        list_all_segments_tool,
        list_metrics_for_segment_tool,
        average_metric_across_segments_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=20,  # ensures the verbose JSON is informative
        return_full_result=True,
    )
    return agent


###############################################################################
# Main CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401 (simple imperative description)
    """Run the LLM agent with the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (passed through to OpenAI)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set as ENV var)")
    parser.add_argument("--api_base", default=None, help="Optional non-default OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt from disk
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the tool-using agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent with the system prompt
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 4️⃣  Persist both the concise and verbose outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "answer": final_answer,
                "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
