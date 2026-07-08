import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# 3rd-party dependency (will be available in the eval environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    list_available_yoy_pairs,
    get_yoy_change,
    get_annual_value,
    get_quarterly_values,
    describe_yoy_change,
    compute_percentage,
)

################################################################################
# Wrap helpers with the @tool decorator so *smolagents* can expose them to the  #
# LLM.                                                                        #
################################################################################


@_tool
def list_all_metrics_tool() -> List[str]:
    """Return every financial-metric name stored in the database.

    Returns:
        List[str]: Alphabetically-sorted metric names such as
            ``["capex", "net_income", "operating_revenue", ...]``.
    """

    return list_all_metrics()


@_tool
def list_available_yoy_pairs_tool(metric: str) -> List[Tuple[int, int]]:
    """Return every (year_from, year_to) pair with a YoY change for *metric*.

    Args:
        metric (str): Metric name, e.g. ``"net_income"``.

    Returns:
        List[Tuple[int, int]]: Sorted list of year pairs.
    """

    return list_available_yoy_pairs(metric)


@_tool
def get_yoy_change_tool(metric: str, year_from: int, year_to: int) -> float:
    """Fetch the YoY change (millions USD) for *metric* between two years.

    Args:
        metric (str): Metric name (e.g. ``"net_income"``).
        year_from (int): Earlier fiscal year.
        year_to (int): Later fiscal year.

    Returns:
        float: Positive for an increase, negative for a decrease.
    """

    return get_yoy_change(metric, year_from, year_to)


@_tool
def get_annual_value_tool(metric: str, year: int) -> float:
    """Return the annual value (in millions USD) for *metric*/*year*.

    Args:
        metric (str): Metric name.
        year (int): Fiscal year.

    Returns:
        float: Annual total in millions USD.
    """

    return get_annual_value(metric, year)


@_tool
def get_quarterly_values_tool(metric: str, year: int) -> List[float]:
    """Return the four quarterly values that sum to the annual total.

    Args:
        metric (str): Metric name.
        year (int): Fiscal year.

    Returns:
        List[float]: Four quarterly numbers.
    """

    return get_quarterly_values(metric, year)


@_tool
def describe_yoy_change_tool(metric: str, year_from: int, year_to: int) -> str:
    """Return a human-readable sentence describing the YoY movement.

    Args:
        metric (str): Metric name.
        year_from (int): Earlier year.
        year_to (int): Later year.

    Returns:
        str: Narrative sentence.
    """

    return describe_yoy_change(metric, year_from, year_to)


@_tool
def compute_percentage_tool(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Compute *numerator / denominator* as a percentage string.

    Args:
        numerator (float): Numerator of the ratio.
        denominator (float): Denominator of the ratio.
        round_to_int (bool, optional): If ``True`` (default) round to whole %.

    Returns:
        str: Percentage such as ``"356%"``.
    """

    return compute_percentage(numerator, denominator, round_to_int)


################################################################################
#                           Agent construction                                 #
################################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Return a *smolagents* ToolCallingAgent wired to the finance tools."""

    tools = [
        list_all_metrics_tool,
        list_available_yoy_pairs_tool,
        get_yoy_change_tool,
        get_annual_value_tool,
        get_quarterly_values_tool,
        describe_yoy_change_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )


################################################################################
#                                   CLI                                        #
################################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model backend")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the model backend")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent
    run_result = agent.run(system_prompt)
    final_answer: str = str(run_result.output).strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise verbose artefacts – fall back to string for non-JSONable types
    verbose_payload: dict[str, Any] = {
        "final_answer": final_answer,
        "messages": run_result.messages,
        "tool_calls": getattr(run_result, "tool_calls", None),
        "steps": getattr(run_result, "steps", None),
    }

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
