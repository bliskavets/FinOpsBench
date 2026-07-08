import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency (is provided by the evaluation harness)                
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the harness is expected to install smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_id,
    list_years_for_metric,
    get_metric_value_for_year,
    compute_average,
    # — The following two are distraction helpers, intentionally unnecessary —
    list_metrics_by_category,
    get_random_metric_value_for_year,
)

###############################################################################
# Wrap the Python helpers with the smolagents @tool decorator so the LLM can  #
# invoke them via the function-calling interface.  Every parameter MUST have  #
# a description in the docstring – otherwise smolagents cannot build a JSON   #
# schema and will raise.                                                      #
###############################################################################


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal identifier for a human-readable metric name.

    Args:
        metric_name: The textual name of the metric (e.g. "tax_benefit").

    Returns:
        The integer *metric_id* that uniquely identifies the metric inside the
        database.
    """
    return get_metric_id(metric_name)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List fiscal years that contain a value for the specified metric.

    Args:
        metric_id: The internal identifier obtained via ``get_metric_id``.

    Returns:
        A chronologically ascending list of fiscal years (e.g. ``[2007, 2008, 2009]``).
    """
    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_value_for_year_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value (in millions) of a metric for a single year.

    Args:
        metric_id: Internal identifier of the metric.
        year: Four-digit fiscal year (e.g. ``2009``).

    Returns:
        The metric's value, expressed in millions of USD, for the given year.
    """
    return get_metric_value_for_year(metric_id, year)


@_make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of several numbers.

    Args:
        numbers: A list of numeric values (floats) for which the average should
                  be calculated.

    Returns:
        The arithmetic mean of the supplied numbers rounded to two decimal
        places.
    """
    return compute_average(numbers)

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools – perfectly valid but NOT needed for the task
# ---------------------------------------------------------------------------


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:
    """Return all metric names that belong to a given category.

    Args:
        category: Category label such as "equity_comp" or "taxation".

    Returns:
        A list of metric names that fall under the specified category.
    """
    return list_metrics_by_category(category)


@_make_tool
def get_random_metric_value_for_year_tool(year: int) -> Dict[str, Any]:
    """Return a random (metric, value) pair for the chosen year.

    Args:
        year: Four-digit fiscal year.

    Returns:
        A dictionary with keys ``metric`` (str) and ``value`` (float).
    """
    return get_random_metric_value_for_year(year)


# ---------------------------------------------------------------------------
# Helper to construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a smolagents ``ToolCallingAgent`` wired to our tools."""

    tools = [
        get_metric_id_tool,
        list_years_for_metric_tool,
        get_metric_value_for_year_tool,
        compute_average_tool,
        # distraction helpers
        list_metrics_by_category_tool,
        get_random_metric_value_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=20,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set via env var)")
    parser.add_argument("--api_base", default=None, help="Optional OpenAI base URL override")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
