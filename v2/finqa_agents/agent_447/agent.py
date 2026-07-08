import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents – lightweight library for LLM-driven tool calling
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – provided by evaluation infra
    raise ImportError(
        "The 'smolagents' package is required but is not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metrics_by_category,
    fetch_metric_id,
    fetch_value_by_id,
    compute_percentage,
    get_metric_description,
    list_all_categories,
    get_peak_exposure,
)

###############################################################################
# Wrap raw helper functions into *smolagents* tools – every argument must be
# documented in the docstring so that smolagents can auto-build a JSON schema.
###############################################################################


@_tool
def list_metrics_by_category_tool(category_name: str) -> List[str]:
    """Return every metric that belongs to the requested risk category.

    Args:
        category_name: Name of the risk category (e.g. ``"credit-risk"``).

    Returns:
        A list of metric names that are members of the specified category.
    """
    return list_metrics_by_category(category_name)


@_tool
def fetch_metric_id_tool(metric_name: str) -> int:
    """Translate a *metric name* into its unique numeric identifier.

    Args:
        metric_name: The canonical metric name as stored in the database.

    Returns:
        The metric's integer primary-key identifier.
    """
    return fetch_metric_id(metric_name)


@_tool
def fetch_value_by_id_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value (in **billions**) recorded for a metric/year.

    Args:
        metric_id: Numeric identifier returned by ``fetch_metric_id_tool``.
        year: Calendar year of interest (e.g. 2017).

    Returns:
        The amount, in billions of USD, for that metric and year.
    """
    return fetch_value_by_id(metric_id, year)


@_tool
def compute_percentage_tool(numerator: float, denominator: float) -> str:
    """Compute *numerator as a percent of denominator*.

    Args:
        numerator: The value that represents the part.
        denominator: The value that represents the whole.

    Returns:
        The percentage rounded to the nearest whole number, formatted like ``"72%"``.
    """
    return compute_percentage(numerator, denominator)


# -------------------------- optional / distractor tools ---------------------


@_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Return the human-readable description for a metric (mostly for context).

    Args:
        metric_name: Canonical metric name whose description is requested.

    Returns:
        A free-text description of the metric.
    """
    return get_metric_description(metric_name)


@_tool
def list_all_categories_tool() -> List[str]:
    """List every risk category contained in the dataset.

    Returns:
        A list of category names.
    """
    return list_all_categories()


@_tool
def get_peak_exposure_tool(year: int) -> float:
    """Return the *peak exposure* (in billions) for the given year (distractor).

    Args:
        year: Calendar year for which peak exposure is requested.

    Returns:
        The peak exposure, in billions of USD.
    """
    return get_peak_exposure(year)


# ---------------------------------------------------------------------------
# Helper to build a fully-wired ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a ToolCallingAgent instance ready for inference."""

    tool_objects = [
        list_metrics_by_category_tool,
        fetch_metric_id_tool,
        fetch_value_by_id_tool,
        compute_percentage_tool,
        # auxiliary tools – not required for the optimal plan but expand search space
        get_metric_description_tool,
        list_all_categories_tool,
        get_peak_exposure_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,
        return_full_result=True,
        verbosity_level=0,
    )


# ---------------------------------------------------------------------------
# CLI entry-point (invoked by the evaluation harness)
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the derivative-risk QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning / tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set via env)")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()
    Path(args.output).write_text(final_answer)

    # Persist verbose artefacts for debugging
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
