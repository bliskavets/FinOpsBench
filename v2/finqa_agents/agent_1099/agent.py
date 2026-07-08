import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment will have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_segment_id,
    fetch_metric_id,
    get_metric_value,
    get_metric_value_by_name,
    compute_operating_income_return,
    calculate_ratio,
    list_available_metrics,
    get_operating_margin_direct,
)

###############################################################################
# Wrap each callable with @_make_tool so the LLM can invoke them.  IMPORTANT:  #
# The decorator auto-generates a JSON schema from the *docstring*, therefore   #
# every parameter **must** be documented.                                     #
###############################################################################


@_make_tool
def fetch_segment_id_tool(segment_name: str) -> int:
    """Return the internal ID for a business segment.

    Args:
        segment_name: Exact (case-insensitive) name of the segment, e.g.
            "performance and applied coatings".

    Returns:
        Integer identifier used inside the synthetic database for this
        segment.
    """
    return fetch_segment_id(segment_name)


@_make_tool
def fetch_metric_id_tool(metric_name: str) -> int:
    """Return the internal ID of a financial metric.

    Args:
        metric_name: Name of the metric, e.g. "net_sales" or
            "segment_income" (case-insensitive).

    Returns:
        Integer identifier of the metric inside the synthetic DB.
    """
    return fetch_metric_id(metric_name)


@_make_tool
def get_metric_value_tool(segment_id: int, metric_id: int, year: int) -> float:
    """Retrieve a metric value (in millions) for a segment / metric / year.

    Args:
        segment_id: Numeric ID of the business segment obtained via
            ``fetch_segment_id_tool``.
        metric_id: Numeric ID of the metric obtained via
            ``fetch_metric_id_tool``.
        year: Fiscal year of interest (e.g., 2005).

    Returns:
        The numeric value for the specified triplet expressed in *millions* of
        currency units.
    """
    return get_metric_value(segment_id, metric_id, year)


@_make_tool
def get_metric_value_by_name_tool(segment_name: str, metric_name: str, year: int) -> float:
    """Convenience wrapper to fetch a metric value by *names*.

    Args:
        segment_name: Business segment name (case-insensitive).
        metric_name: Metric name (case-insensitive).
        year: Fiscal year (e.g., 2005).

    Returns:
        Metric value in millions for the given parameters.
    """
    return get_metric_value_by_name(segment_name, metric_name, year)


@_make_tool
def compute_operating_income_return_tool(net_sales_millions: float, segment_income_millions: float) -> float:
    """Compute operating-income return (margin) as a percentage.

    Args:
        net_sales_millions: Net sales figure in millions.
        segment_income_millions: Segment income (operating income) in millions.

    Returns:
        Margin expressed as a **percentage**, e.g., 17.4 corresponds to
        17.4%.
    """
    return compute_operating_income_return(net_sales_millions, segment_income_millions)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Generic percentage helper (numerator / denominator * 100).

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must not be zero).

    Returns:
        Resulting percentage value.
    """
    return calculate_ratio(numerator, denominator)


@_make_tool
def list_available_metrics_tool(segment_name: str, year: int) -> List[str]:
    """List all metric names available for a segment in a given year.

    Args:
        segment_name: Name of the business segment (case-insensitive).
        year: Fiscal year to inspect.

    Returns:
        A list of metric names present in the database for the specified
        segment/year.
    """
    return list_available_metrics(segment_name, year)


@_make_tool
def get_operating_margin_direct_tool(segment_name: str, year: int) -> float:
    """Fetch pre-computed operating margin if stored.

    Args:
        segment_name: Business segment name (case-insensitive).
        year: Fiscal year.

    Returns:
        Operating margin percentage stored directly in the DB.

    Note:
        This value *may* be absent (raises an error) because the task can be
        solved without it; it exists mainly as a decoy.
    """
    return get_operating_margin_direct(segment_name, year)


# ---------------------------------------------------------------------------
# Helper to construct the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired with our financial tools.

    Args:
        model_name: Name of the OpenAI-compatible chat model.
        api_key: API key for the model provider.
        api_base: Optional custom API base URL.

    Returns:
        An instantiated ``ToolCallingAgent`` ready to answer queries.
    """

    tools = [
        fetch_segment_id_tool,
        fetch_metric_id_tool,
        get_metric_value_tool,
        get_metric_value_by_name_tool,
        compute_operating_income_return_tool,
        calculate_ratio_tool,
        list_available_metrics_tool,
        get_operating_margin_direct_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous limit yet bounded
        verbosity_level=20,    # capture detailed trace
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent on the synthetic environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool-use trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or set OPENAI_API_KEY env var)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (for compatible providers)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()
    final_answer_line = final_answer.splitlines()[0]

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer_line)

    verbose_payload = {
        "final_answer": final_answer_line,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
