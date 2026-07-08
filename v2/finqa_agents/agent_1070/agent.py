import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

# ---------------------------------------------------------------------------
# smolagents (the evaluation environment is expected to have it pre-installed)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – will surface clearly in CI
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_continents,
    list_metrics,
    get_metric_for_continent_and_year,
    get_worldwide_total_for_year,
    calculate_percentage,
    # Distractors – exposed as well so the agent sees the full surface area
    get_metric_for_year_across_continents,
    compare_metric_between_years,
)

###############################################################################
# 1️⃣  Wrap every helper with @smolagents.tools.tool so it becomes invocable
#     by the LLM.  IMPORTANT:  Each function *must* have a return-type hint or
#     smolagents will raise TypeHintParsingException.
###############################################################################

@make_tool
def list_all_continents_tool() -> List[str]:
    """Return the list of canonical continent names present in the database.

    Returns:
        List[str]: For example ``["The Americas", "Europe", ...]``.
    """
    return list_all_continents()


@make_tool
def list_metrics_tool() -> List[str]:
    """Return the set of metric names that can be queried.

    Returns:
        List[str]: Metric names available in the DB, e.g. ``["doors", "revenue", ...]``.
    """
    return list_metrics()


@make_tool
def get_metric_for_continent_and_year_tool(continent: str, fiscal_year: int, metric: str) -> float:
    """Fetch a numeric metric for a specific continent and fiscal year.

    Args:
        continent (str): Canonical continent name (e.g. ``"The Americas"``).
        fiscal_year (int): Four-digit fiscal year (e.g. ``2012``).
        metric (str): Metric name to retrieve (e.g. ``"doors"``).

    Returns:
        float: The metric value.  For ``metric='doors'`` this will be an integer-like float.
    """
    return get_metric_for_continent_and_year(continent, fiscal_year, metric)


@make_tool
def get_worldwide_total_for_year_tool(fiscal_year: int, metric: str) -> float:
    """Return the worldwide total for a given metric and fiscal year.

    Args:
        fiscal_year (int): Four-digit fiscal year (e.g. ``2012``).
        metric (str): Metric name (e.g. ``"doors"``).

    Returns:
        float: Worldwide total value for the metric.
    """
    return get_worldwide_total_for_year(fiscal_year, metric)


@make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 0) -> str:
    """Convert a fraction into a human-readable percentage string.

    Args:
        part (float): Numerator of the fraction.
        whole (float): Denominator of the fraction.
        decimals (int, optional): Number of decimal places to include in the
            output.  ``0`` (default) rounds to the nearest integer percentage.

    Returns:
        str: Percentage string such as ``"60%"`` or ``"60.00%"``.
    """
    return calculate_percentage(part, whole, decimals=decimals)

# ---------------------------------------------------------------------------
# Distractor tools – *not required* to solve the task but exposed nonetheless
# ---------------------------------------------------------------------------

@make_tool
def get_metric_for_year_across_continents_tool(fiscal_year: int, metric: str) -> List[Tuple[str, float]]:
    """Return metric values for **all** continents in a given year.

    Args:
        fiscal_year (int): Four-digit fiscal year.
        metric (str): Metric name.

    Returns:
        List[Tuple[str, float]]: A list of ``(continent, value)`` tuples.
    """
    return get_metric_for_year_across_continents(fiscal_year, metric)


@make_tool
def compare_metric_between_years_tool(continent: str, metric: str, year_1: int, year_2: int) -> float:
    """Return the absolute change in a metric for a continent between two years.

    Args:
        continent (str): Continent name.
        metric (str): Metric name.
        year_1 (int): First fiscal year.
        year_2 (int): Second fiscal year.

    Returns:
        float: ``metric_value(year_2) - metric_value(year_1)``.
    """
    return compare_metric_between_years(continent, metric, year_1, year_2)

###############################################################################
# 2️⃣  Build the ToolCallingAgent wired to these tools
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Underlying chat-model name (e.g. ``"gpt-3.5-turbo"``).
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Alternate base URL (optional).

    Returns:
        ToolCallingAgent: Configured agent ready to ``run(system_prompt)``.
    """

    tools = [
        list_all_continents_tool,
        list_metrics_tool,
        get_metric_for_continent_and_year_tool,
        get_worldwide_total_for_year_tool,
        calculate_percentage_tool,
        # Distractors
        get_metric_for_year_across_continents_tool,
        compare_metric_between_years_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# 3️⃣  CLI – mirrors the interface required by the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Run the distribution-doors QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="Provider API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning/tool calls")

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Read system prompt & build agent
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # ------------------------------------------------------------------
    # 2. Invoke agent
    # ------------------------------------------------------------------
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3. Persist outputs for evaluation & debugging
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
