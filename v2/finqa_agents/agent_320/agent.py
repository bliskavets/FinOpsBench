import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – the evaluation harness will provide *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – visible error if env is wrong
    raise ImportError(
        "The 'smolagents' package is required for this script to run.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    list_years_with_backlog,
    get_monthly_backlog,
    average,
    list_financial_metrics,
    get_metric_value,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################
# Every helper is wrapped with @tool so that the LLM can invoke it.  The        #
# docstrings *must* follow Google-style with explicit **Args** for each        #
# parameter or smolagents will raise a DocstringParsingException.              #
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return the names of all business segments tracked in the finance DB.

    Returns:
        List[str]: A sorted list of segment names (e.g., ["Aeronautics", …]).
    """
    return list_segments()


@_make_tool
def list_years_with_backlog_tool(segment_name: str) -> List[int]:
    """List the calendar years that contain a December backlog entry.

    Args:
        segment_name: Human-readable business segment name (e.g., "Aeronautics").

    Returns:
        List[int]: Years for which month-12 backlog is available for the segment.
    """
    return list_years_with_backlog(segment_name)


@_make_tool
def get_monthly_backlog_tool(segment_name: str, year: int, month: int) -> int:
    """Return the backlog for a given segment/year/month.

    Args:
        segment_name: Business segment name (e.g., "Aeronautics").
        year: Calendar year (e.g., 2014).
        month: Calendar month from **1** (January) to **12** (December).

    Returns:
        int: Backlog value in millions of USD for the specified period.
    """
    return get_monthly_backlog(segment_name, year, month)


@_make_tool
def average_tool(values: List[int]) -> float:
    """Compute the arithmetic mean of a list of integers.

    Args:
        values: A non-empty list of integers.

    Returns:
        float: The arithmetic average of the supplied values.
    """
    return average(values)

###############################################################################
#  Distraction / supplementary tools (not needed for optimal solution)        #
###############################################################################


@_make_tool
def list_financial_metrics_tool() -> List[str]:
    """Return the names of generic financial metrics stored in the database.

    Returns:
        List[str]: Metric names such as ``["net_sales", "operating_profit", …]``.
    """
    return list_financial_metrics()


@_make_tool
def get_metric_value_tool(metric_name: str, segment_name: str, year: int) -> int:
    """Retrieve a value for an arbitrary financial metric (decoy helper).

    Args:
        metric_name: The metric to fetch (e.g., "net_sales").
        segment_name: Business segment name.
        year: Calendar year.

    Returns:
        int: The requested metric value (units depend on metric).
    """
    return get_metric_value(metric_name, segment_name, year)

###############################################################################
#                             Agent construction                              #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our tool wrappers.

    Args:
        model_name: Identifier of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (if required).
        api_base: Alternate API base URL (optional).

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tool_registry = [
        list_segments_tool,
        list_years_with_backlog_tool,
        get_monthly_backlog_tool,
        average_tool,
        # Distraction tools ---------------------------------------------------
        list_financial_metrics_tool,
        get_metric_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,           # generous cap
        verbosity_level=20,     # include tool call traces in verbose output
        return_full_result=True,
    )
    return agent

###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # The ToolCallingAgent returns a rich object. `.output` is the model's
    # final message content after all tool invocations.
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs for the evaluator
    Path(args.output).write_text(final_answer)

    # Store verbose info (messages, intermediate tool calls) as JSON for audit
    verbose_payload = {
        "output": final_answer,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
