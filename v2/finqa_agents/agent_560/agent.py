import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents* (the evaluation environment will provide)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementation functions (imported from our toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metrics_in_category as _list_metrics_in_category,
    get_metric_value_for_year as _get_metric_value_for_year,
    compute_sum as _compute_sum,
    compute_percent_change as _compute_percent_change,
    get_metric_description as _get_metric_description,
)

###############################################################################
# Tool wrappers exposed to the LLM via *smolagents*
###############################################################################


@_make_tool
def list_metrics_in_category_tool(category_name: str) -> List[str]:
    """Return the metric *codes* that belong to a specified category.

    Args:
        category_name (str): Name of the category whose metric codes are
            requested (e.g., "intangibles_2014_net_components").

    Returns:
        List[str]: A list of metric codes linked to the category.
    """

    return _list_metrics_in_category(category_name)


@_make_tool
def get_metric_value_for_year_tool(metric_code: str, year: int) -> Optional[float]:
    """Fetch the numeric *value* for a metric in a particular fiscal year.

    Args:
        metric_code (str): Unique identifier of the metric (e.g., "goodwill").
        year (int): Fiscal year of interest (e.g., 2008).

    Returns:
        Optional[float]: The recorded value, or **None** if the metric/year
        pair is absent in the database.
    """

    return _get_metric_value_for_year(metric_code, year)


@_make_tool
def compute_sum_tool(numbers: List[float]) -> float:
    """Compute the arithmetic sum of several numbers.

    Args:
        numbers (List[float]): Collection of numeric values to be added.

    Returns:
        float: The total of the input numbers (0.0 for an empty list).
    """

    return _compute_sum(numbers)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Calculate the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline value (denominator).
        new_value (float): Subsequent value (numerator).

    Returns:
        float: Signed percentage change (positive for increase, negative for
        decrease).
    """

    return _compute_percent_change(old_value, new_value)


@_make_tool
def get_metric_description_tool(metric_code: str) -> Optional[str]:
    """Return a short human-readable description of a metric code.

    Args:
        metric_code (str): Code whose description is requested.

    Returns:
        Optional[str]: The description, or **None** when unavailable.
    """

    return _get_metric_description(metric_code)


###############################################################################
# Helper – build the ToolCallingAgent with toolbox wired-in
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* equipped with our financial tools."""

    tools = [
        list_metrics_in_category_tool,
        get_metric_value_for_year_tool,
        compute_sum_tool,
        compute_percent_change_tool,
        get_metric_description_tool,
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
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the given system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial-QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the language model provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the LLM API")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="File where the agent's reasoning & tool-call trace will be saved (JSON)",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 'result' is a ToolRunResult; its .output holds the final answer (string)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()