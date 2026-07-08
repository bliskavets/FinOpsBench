import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra must provide the package
    raise ImportError(
        "The 'smolagents' package is required to run agent.py.  Install it via\n"
        "   pip install smolagents\n" + f"Original error: {exc}"
    )

# ---------------------------------------------------------------------------
# Domain-specific functions imported from the *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_divisions,
    get_available_metrics,
    get_available_years_for_metric,
    get_metric_value,
    get_quarterly_sales,
    sum_quarterly_sales,
    compute_average,
    get_full_year_net_sales_via_quarters,
    get_mst_net_sales_legacy,
)

################################################################################
# Wrapper helpers – decorate every plain-python callable with @tool so that the
# LLM agent can discover the JSON schema for input / output automatically.
################################################################################

@_make_tool
def list_divisions_tool() -> List[str]:
    """Return the names of all business divisions stored in the database."""
    return list_divisions()


@_make_tool
def get_available_metrics_tool(division_name: str) -> List[str]:
    """List the metric names recorded for a specific business division.

    Args:
        division_name: Name of the division (e.g. "MST").

    Returns:
        A list containing the distinct metric names available for the division.
    """
    return get_available_metrics(division_name)


@_make_tool
def get_available_years_for_metric_tool(division_name: str, metric_name: str) -> List[int]:
    """Return the fiscal years where a metric exists for the given division.

    Args:
        division_name: Name of the business division (e.g. "MST").
        metric_name:   Financial metric, such as ``"net_sales"`` or ``"backlog"``.

    Returns:
        Sorted list of integer years for which the metric is present.
    """
    return get_available_years_for_metric(division_name, metric_name)


@_make_tool
def get_metric_value_tool(division_name: str, year: int, metric_name: str) -> int:
    """Fetch the numeric value for (division, year, metric).

    Args:
        division_name: Name of the business division.
        year:          Fiscal year of interest (e.g. 2015).
        metric_name:   Metric to retrieve (e.g. ``"net_sales"``).

    Returns:
        The metric value as an integer (typically millions of USD).
    """
    return get_metric_value(division_name, year, metric_name)


@_make_tool
def get_quarterly_sales_tool(division_name: str, year: int) -> List[int]:
    """Return the four quarterly net-sales figures for a division and year.

    Args:
        division_name: Business segment (e.g. "MST").
        year:          Fiscal year (e.g. 2014).

    Returns:
        A list of four integers – the sales for Q1, Q2, Q3 and Q4 (in millions).
    """
    return get_quarterly_sales(division_name, year)


@_make_tool
def sum_quarterly_sales_tool(values: List[int]) -> int:
    """Sum four quarterly net-sales values into a full-year total.

    Args:
        values: A list containing exactly four integers (the quarterly figures).

    Returns:
        The annual total, computed as the sum of the four values.
    """
    return sum_quarterly_sales(values)


@_make_tool
def compute_average_tool(values: List[int]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        values: List of numeric values.

    Returns:
        The average (float).
    """
    return compute_average(values)


@_make_tool
def get_full_year_net_sales_via_quarters_tool(division_name: str, year: int) -> int:
    """Return annual net-sales by aggregating the four quarters.

    Args:
        division_name: Business division name.
        year:          Fiscal year.

    Returns:
        Full-year net-sales (in millions of USD).
    """
    return get_full_year_net_sales_via_quarters(division_name, year)


@_make_tool
def get_mst_net_sales_legacy_tool(year: int) -> int:
    """Directly return MST net-sales from the legacy helper table.

    Args:
        year: Fiscal year (e.g. 2013).

    Returns:
        Net-sales for MST, in millions of USD.
    """
    return get_mst_net_sales_legacy(year)


# List of Tool objects presented to the agent
_TOOL_OBJECTS: List[Tool] = [
    list_divisions_tool,
    get_available_metrics_tool,
    get_available_years_for_metric_tool,
    get_metric_value_tool,
    get_quarterly_sales_tool,
    sum_quarterly_sales_tool,
    compute_average_tool,
    get_full_year_net_sales_via_quarters_tool,
    get_mst_net_sales_legacy_tool,
]

# ---------------------------------------------------------------------------
# Helper for instantiating the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up to our tool set."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=12,            # generous budget
        return_full_result=True,  # so we can capture reasoning + trace
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the MST financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's full trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result: Any = agent.run(system_prompt)

    # The returned object from smolagents exposes `.output`.  Some builds also
    # expose `.messages`.  We handle both defensively.
    final_answer: str = str(getattr(agent_result, "output", agent_result)).strip()
    reasoning_trace = getattr(agent_result, "messages", "<trace unavailable>")

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"output": final_answer, "messages": reasoning_trace}, indent=2, default=str)
    )


if __name__ == "__main__":
    main()
