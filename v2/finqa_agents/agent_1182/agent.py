import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (expected to be available in eval runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError as exc:  # pragma: no cover – provided by eval infra
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metric_ids,
    get_metric_name,
    get_metric_value,
    compute_ratio,
    list_metrics_by_category,
    top_metrics_for_year,
    compute_delta,
)

###############################################################################
#                              TOOL WRAPPERS                                 #
###############################################################################
# Each low-level Python function is wrapped with the `@tool` decorator so that
# the LLM can invoke it by name with JSON arguments.  The docstrings MUST list
# every argument so that smolagents can build a JSON schema.                  #
###############################################################################


@_tool
def search_metric_ids_tool(name_query: str) -> List[int]:
    """Return metric_id values whose stored metric *name* contains *name_query*.

    Args:
        name_query: Substring to search for (case-insensitive).

    Returns:
        A list of integer metric_id values matching the query.
    """
    return search_metric_ids(name_query)


@_tool
def get_metric_name_tool(metric_id: int) -> str:
    """Resolve *metric_id* to its canonical metric name.

    Args:
        metric_id: The numeric identifier of the metric whose name is desired.

    Returns:
        The canonical metric name stored in the database for *metric_id*.
    """
    return get_metric_name(metric_id)


@_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value for *metric_id* in *year*.

    Args:
        metric_id: Identifier of the metric.
        year: Fiscal year (e.g., 2009).

    Returns:
        The numeric value stored for the specified metric and year.
    """
    return get_metric_value(metric_id, year)


@_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute *numerator / denominator* rounded to *precision* decimals.

    Args:
        numerator: The dividend value.
        denominator: The divisor value.
        precision: Number of decimal places to round the result to (default 2).

    Returns:
        The rounded ratio.
    """
    return compute_ratio(numerator, denominator, precision)


@_tool
def list_metrics_by_category_tool(category: str) -> List[Tuple[int, str]]:
    """List all (metric_id, name) pairs that belong to *category*.

    Args:
        category: Category label to filter metrics (e.g., "repurchase reserve").

    Returns:
        A list of tuples where each tuple contains (metric_id, metric_name).
    """
    return list_metrics_by_category(category)


@_tool
def top_metrics_for_year_tool(year: int, n: int = 5) -> List[Tuple[str, float]]:
    """Return the *n* metrics with the highest absolute values for *year*.

    Args:
        year: Fiscal year of interest.
        n: Number of top metrics to return (default 5).

    Returns:
        A list of tuples (metric_name, absolute_value) sorted descending.
    """
    return top_metrics_for_year(year, n)


@_tool
def compute_delta_tool(metric_id: int, year_start: int, year_end: int) -> float:
    """Return value(year_end) − value(year_start) for *metric_id*.

    Args:
        metric_id: Identifier of the metric.
        year_start: Beginning year.
        year_end: Ending year.

    Returns:
        The arithmetic difference between the two yearly values.
    """
    return compute_delta(metric_id, year_start, year_end)

###############################################################################
#                           AGENT CONSTRUCTION                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all available tools."""

    tools = [
        search_metric_ids_tool,
        get_metric_name_tool,
        get_metric_value_tool,
        compute_ratio_tool,
        list_metrics_by_category_tool,
        top_metrics_for_year_tool,
        compute_delta_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                               CLI DRIVER                                    #
###############################################################################

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning & tool-call transcript")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # The smolagents API returns a rich object when return_full_result=True
    if hasattr(result, "output"):
        final_answer = str(result.output).strip()
        verbose_payload = {
            "output": result.output,
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
        }
    else:  # Fallback – `run` may directly return a string in older versions
        final_answer = str(result).strip()
        verbose_payload = {"output": final_answer, "messages": []}

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()