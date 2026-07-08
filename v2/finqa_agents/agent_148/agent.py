import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in our environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_value,
    compute_absolute_growth,
    get_yoy_variance,
    calculate_percentage,
    list_all_metrics,
    get_quarterly_variance,
    get_variance_breakdown,
)

###############################################################################
# Tool wrappers
###############################################################################
# Each "*_tool" function is exposed to the language model through the
# `@_tool` decorator.  **Important**: smolagents requires the docstring to
# contain a description for *every* parameter so that a JSON schema can be
# generated automatically.  We therefore follow Google-style docstrings.
###############################################################################


@_tool
def get_metric_value_tool(year: str, metric_name: str) -> float:
    """Return the stored numeric value for a metric in a specific fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. "2010").
        metric_name: Name of the metric, such as "net_revenue".

    Returns:
        The requested metric value as a float (unit: millions of USD).
    """

    return get_metric_value(year, metric_name)


@_tool
def compute_absolute_growth_tool(start_year: str, end_year: str, metric_name: str) -> float:
    """Compute absolute growth for a metric between two fiscal years.

    Growth is defined as:  value(end_year) − value(start_year).

    Args:
        start_year: The base fiscal year (e.g. "2009").
        end_year: The comparison fiscal year (e.g. "2010").
        metric_name: The metric for which growth is to be calculated, for
            example "net_revenue".

    Returns:
        Absolute growth expressed in the same units as the underlying data
        (millions of USD).
    """

    return compute_absolute_growth(start_year, end_year, metric_name)


@_tool
def get_yoy_variance_tool(metric_name: str) -> float:
    """Return the recorded *Year-over-Year* variance amount for a metric.

    Args:
        metric_name: Name of the metric whose YoY variance is requested, e.g.
            "net_wholesale_revenue".

    Returns:
        YoY variance amount (millions of USD) stored in the internal database.
    """

    return get_yoy_variance(metric_name)


@_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Format *part / whole* as a percentage string.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        precision: Number of decimal places to include in the resulting string.
            Defaults to ``1``.

    Returns:
        A string representing the percentage, suffixed with "%", for example
        "50.3%".
    """

    return calculate_percentage(part, whole, precision)


# ----------------------------- supplementary tools -----------------------------


@_tool
def list_all_metrics_tool() -> List[str]:
    """List the names of *all* metrics contained in the database.

    Returns:
        A list of metric names as strings.  Mostly informational.
    """

    return list_all_metrics()


@_tool
def get_quarterly_variance_tool(metric_name: str) -> float:
    """Return the quarter-over-quarter variance for a given metric.

    Args:
        metric_name: The metric of interest.

    Returns:
        QoQ variance amount (millions of USD).  Usually not pertinent to the
        YoY-oriented question at hand, but exposed for completeness.
    """

    return get_quarterly_variance(metric_name)


@_tool
def get_variance_breakdown_tool(metric_name: str) -> List[Tuple[str, float]]:
    """Return detailed variance breakdown components for a metric.

    Args:
        metric_name: The target metric (e.g. "net_wholesale_revenue").

    Returns:
        A list of tuples where each tuple contains a component name and its
        contribution to the variance in millions of USD.
    """

    return get_variance_breakdown(metric_name)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Build and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Identifier of the chat model (default: gpt-3.5-turbo-0613).
        api_key: API key for the model provider, if required.
        api_base: Optional custom base URL for the API.

    Returns:
        An initialised ``ToolCallingAgent`` instance ready for execution.
    """

    tool_suite = [
        get_metric_value_tool,
        compute_absolute_growth_tool,
        get_yoy_variance_tool,
        calculate_percentage_tool,
        list_all_metrics_tool,
        get_quarterly_variance_tool,
        get_variance_breakdown_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_suite,
        model=model,
        max_steps=10,
        verbosity_level=20,  # capture reasoning for verbose output file
        return_full_result=True,
    )


###############################################################################
# CLI entry-point compatible with evaluation harness
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent on the supplied system prompt and store its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if required).")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs – plain answer and verbose trace
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_json_dict() if hasattr(m, "to_json_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
