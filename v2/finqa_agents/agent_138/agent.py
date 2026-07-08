import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents – lightweight framework for tool-calling LLMs
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – installed inside eval container
    raise ImportError(
        "The 'smolagents' package is required to run this script.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    list_metrics_for_segment,
    get_segment_metric_value,
    get_metric_timeseries,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Wrap the helpers above so that *smolagents* can introspect their signatures
# and automatically build JSON schemas.
# IMPORTANT:  The “docstring parsing” used by smolagents expects **Google-style**
# docstrings with an "Args:" / "Returns:" block that documents *every* argument.
# ---------------------------------------------------------------------------

@make_tool
def list_available_segments_tool() -> List[str]:
    """List every business segment stored in the finance database.

    Returns:
        List[str]: A sorted list containing the exact segment names as stored in the
        DB (e.g. ["Aeronautics", "Space Systems", ...]).
    """

    return list_available_segments()


@make_tool
def list_metrics_for_segment_tool(segment: str) -> List[str]:
    """Return all metric identifiers tracked for a given business segment.

    Args:
        segment (str): Exact name of the segment (case-sensitive) as returned by
            `list_available_segments_tool`.

    Returns:
        List[str]: Alphabetically sorted list of metric names (e.g.
        ["backlog", "net_sales", "operating_profit", ...]).
    """

    return list_metrics_for_segment(segment)


@make_tool
def get_segment_metric_value_tool(year: int, segment: str, metric: str) -> float:
    """Fetch a single numeric fact for (year, segment, metric).

    Args:
        year (int): Fiscal year (e.g. 2015).
        segment (str): Business segment name (e.g. "Space Systems").
        metric (str): Metric identifier (e.g. "net_sales").  Comparison is
            case-insensitive.

    Returns:
        float: Numeric value stored in the database (e.g. 9105.0).
    """

    return get_segment_metric_value(year, segment, metric)


@make_tool
def get_metric_timeseries_tool(segment: str, metric: str, start_year: int, end_year: int) -> Dict[int, float]:
    """Retrieve a {year -> value} mapping over a multi-year interval.

    Args:
        segment (str): Business segment name.
        metric (str): Metric identifier.
        start_year (int): First year in the interval (inclusive).
        end_year (int): Last year in the interval (inclusive).

    Returns:
        Dict[int, float]: Dictionary mapping each year within the interval to
        its corresponding numeric value.
    """

    return get_metric_timeseries(segment, metric, start_year, end_year)


@make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float, precision: int = 1) -> str:
    """Compute and format the percentage change between two values.

    Args:
        start_value (float): Baseline value.
        end_value (float): Comparison value.
        precision (int, optional): Number of decimal places to keep (default = 1).

    Returns:
        str: Formatted percentage string (e.g. "-1.1%", "10.0%").
    """

    return calculate_percentage_change(start_value, end_value, precision)


TOOLS = [
    list_available_segments_tool,
    list_metrics_for_segment_tool,
    get_segment_metric_value_tool,
    get_metric_timeseries_tool,
    calculate_percentage_change_tool,
]

# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent wired to our domain tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent with the finance toolbox attached.

    Args:
        model_name (str): Chat-model identifier understood by *smolagents* (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI API key (falls back to env var if None).
        api_base (Optional[str]): Custom base URL for OpenAI-compatible endpoints.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=8,
        verbosity_level=20,  # produce detailed reasoning for the verbose log
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – script entry-point
    parser = argparse.ArgumentParser(
        description="Run the LLM agent to answer the Space-Systems net-sales question."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set globally)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # 3️⃣  Persist artefacts so that the evaluation harness can grade / debug
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()