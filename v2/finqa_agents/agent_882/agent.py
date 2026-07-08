import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# smolagents imports – LLM wrapper + tool abstraction helpers
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment must supply smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    list_metric_names,
    get_segment_id,
    get_metric_id,
    get_financial_metric_value,
    compute_percentage,
    get_top_metrics_by_value,
)

###############################################################################
# Public tool wrappers exposed to the language-model agent
###############################################################################


@make_tool
def list_available_segments_tool() -> List[str]:
    """Return the names of all business segments stored in the database."""

    return list_available_segments()


@make_tool
def list_metric_names_tool() -> List[str]:
    """Return every individual metric name present in the database (may include noise)."""

    return list_metric_names()


@make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Convert a human-readable *segment_name* (e.g., "Investing & Lending") into the corresponding internal numeric ID.

    Args:
        segment_name: Exact segment name as returned by list_available_segments().
    Returns:
        Integer primary-key ID for the given segment.
    """

    return get_segment_id(segment_name)


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Convert a human-readable *metric_name* (e.g., "equity securities") into the corresponding internal numeric ID.

    Args:
        metric_name: Exact metric name as returned by list_metric_names().
    Returns:
        Integer primary-key ID for the given metric.
    """

    return get_metric_id(metric_name)


@make_tool
def get_financial_metric_value_tool(segment_id: int, metric_id: int, year: int) -> float:
    """Return the stored numeric *value* for a (segment_id, metric_id, year) tuple.

    Args:
        segment_id: Numeric ID obtained via get_segment_id_tool().
        metric_id:  Numeric ID obtained via get_metric_id_tool().
        year:       Four-digit fiscal year (e.g., 2014).
    Returns:
        Metric value as a float (units: USD in millions).
    """

    return get_financial_metric_value(segment_id, metric_id, year)


@make_tool
def compute_percentage_tool(numerator: float, denominator: float, rounding: int = 0) -> str:
    """Compute *numerator / denominator* expressed as a percentage string.

    Args:
        numerator:   Portion of interest.
        denominator: Total amount.
        rounding:    Number of decimal places to include; default 0 (whole-number percent).
    Returns:
        Percentage string such as "67%" or "67.2%".
    """

    return compute_percentage(numerator, denominator, rounding)


@make_tool
def get_top_metrics_by_value_tool(segment_name: str, year: int, top_n: int = 3) -> Dict[str, float]:
    """Return the *top_n* metrics with the highest values for a given segment and year.

    Args:
        segment_name: Business-segment name.
        year:         Fiscal year.
        top_n:        Number of results to return (default 3).
    Returns:
        Mapping of metric names to their numeric values, sorted descending by value.
    """

    return get_top_metrics_by_value(segment_name, year, top_n)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the finance-reasoning toolset."""

    tool_objects = [
        list_available_segments_tool,
        list_metric_names_tool,
        get_segment_id_tool,
        get_metric_id_tool,
        get_financial_metric_value_tool,
        compute_percentage_tool,
        get_top_metrics_by_value_tool,  # distraction – not required for optimal plan
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the Goldman-Sachs financial-reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional; env var also works)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL if using a proxy API")
    parser.add_argument("--output", required=True, help="File in which to store the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file in which to store the agent's reasoning steps & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣ Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # returns an object with `.output` and `.messages`

    # 3️⃣ Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()