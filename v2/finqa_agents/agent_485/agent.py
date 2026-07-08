import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – installed by evaluation infra
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_range_bounds,
    compute_average,
    format_percentage,
)

###############################################################################
# Tool wrappers – every decorated function becomes a callable *Tool* object  #
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return the list of all metric names stored in the synthetic database."""

    return list_available_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Resolve a metric name to its internal numeric id.

    Args:
        metric_name: Human-readable metric name (e.g. ``"risk_free_rate"``).

    Returns:
        The integer id that uniquely identifies the metric in the database.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_range_bounds_tool(metric_id: int, year: int) -> Tuple[float, float]:
    """Return the (min, max) values for *metric_id* in *year*.

    Args:
        metric_id: Internal numeric identifier of the metric.
        year: Four-digit calendar year (e.g. ``2018``).

    Returns:
        A tuple ``(min_value, max_value)`` representing the stored range.
    """

    return get_range_bounds(metric_id, year)


@_make_tool
def compute_average_tool(min_value: float, max_value: float) -> float:
    """Compute the arithmetic mean of two numeric endpoints.

    Args:
        min_value: Lower bound of the range.
        max_value: Upper bound of the range.

    Returns:
        The average of ``min_value`` and ``max_value``.
    """

    return compute_average(min_value, max_value)


@_make_tool
def format_percentage_tool(value: float, digits: int = 3) -> str:
    """Format *value* as a percentage string.

    Args:
        value: Numeric rate (e.g. ``1.875``).
        digits: Number of decimal places to keep (default: 3).

    Returns:
        A cleaned percentage string such as ``"1.875%"``.
    """

    return format_percentage(value, digits)


# ---------------------------------------------------------------------------
# Agent factory helper
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the domain tools."""

    tools = [
        list_available_metrics_tool,
        get_metric_id_tool,
        get_range_bounds_tool,
        compute_average_tool,
        format_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,       # generous for this simple task
        verbosity_level=20,  # capture reasoning in verbose output
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the full agent run (messages, tool calls, etc.)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer: str = run_result.output.strip()
    Path(args.output).write_text(final_answer)

    # Verbose JSON output – convert the dataclass to a serialisable dict
    Path(args.output_verbose).write_text(json.dumps(run_result, default=str, indent=2))


if __name__ == "__main__":
    main()
