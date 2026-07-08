import argparse
import json
from pathlib import Path
from typing import List, Literal, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific functions coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_derivative_metrics,
    get_specific_derivative_metric,
    get_fair_value_derivative_receivables,
    compare_two_numbers,
    get_segment_financial_metric,  # distraction
)

# ---------------------------------------------------------------------------
# Wrap each domain function with smolagents' @tool decorator
# ---------------------------------------------------------------------------


@make_tool
def list_available_derivative_metrics_tool(year: int) -> List[str]:
    """Return all derivative metric names that exist for *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2018``).

    Returns:
        A list of metric names (strings) available for that year.
    """
    return list_available_derivative_metrics(year)


@make_tool
def get_specific_derivative_metric_tool(year: int, metric_name: str) -> float:
    """Fetch a concrete derivative metric value.

    Args:
        year: Fiscal year of interest (e.g. ``2017``).
        metric_name: Name of the derivative metric (e.g. ``"fair_value_receivables"``).

    Returns:
        Numeric value (USD billions) for the requested metric and year.
    """
    return get_specific_derivative_metric(year, metric_name)


@make_tool
def get_fair_value_derivative_receivables_tool(year: int) -> float:
    """Direct helper that returns the *fair value of derivative receivables* for *year*.

    Args:
        year: Fiscal year (e.g. ``2018``).

    Returns:
        Fair value of derivative receivables (USD billions).
    """
    return get_fair_value_derivative_receivables(year)


@make_tool
def compare_two_numbers_tool(first: float, second: float) -> Literal["greater", "less", "equal"]:
    """Compare two numbers.

    Args:
        first: First numeric value.
        second: Second numeric value.

    Returns:
        "greater" if *first* > *second*; "less" if *first* < *second*; otherwise "equal".
    """
    return compare_two_numbers(first, second)


@make_tool
def get_segment_financial_metric_tool(segment_name: str, year: int, metric_name: str) -> float:
    """Return a financial metric for a business segment (mostly irrelevant here).

    Args:
        segment_name: Name of the business segment (e.g. ``"Asset Management"``).
        year: Fiscal year of interest (e.g. ``2019``).
        metric_name: Name of the metric (e.g. ``"revenue"``).

    Returns:
        The requested metric expressed in USD billions.
    """
    return get_segment_financial_metric(segment_name, year, metric_name)


# ---------------------------------------------------------------------------
# Helper: build a ToolCallingAgent wired to the tools above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent with our toolset."""

    tools = [
        list_available_derivative_metrics_tool,
        get_specific_derivative_metric_tool,
        get_fair_value_derivative_receivables_tool,
        compare_two_numbers_tool,
        get_segment_financial_metric_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=2,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the derivative-receivables QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning / tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣ Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣ Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
