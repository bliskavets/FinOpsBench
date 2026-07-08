import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# smolagents dependency
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluator will provide it
    raise ImportError(
        "The 'smolagents' package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py. Import the necessary fns.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_metric_categories,
    list_metrics_for_year,
    fetch_metric_value,
    fetch_equity_metrics,
    calculate_percentage_change,
    fetch_revenue,
    fetch_net_income,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Tool wrappers – every parameter must be documented for smolagents’ parser.  #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all calendar years that have *any* metric data recorded.

    Returns:
        List[int]: Sorted list of years present in the synthetic database.
    """

    return list_available_years()


@_make_tool
def list_metric_categories_tool() -> List[str]:
    """Return the names of every metric category stored in the database.

    Returns:
        List[str]: Examples include "Equity" or "Income Statement".
    """

    return list_metric_categories()


@_make_tool
def list_metrics_for_year_tool(year: int) -> List[str]:
    """List every metric label that exists for a specific year.

    Args:
        year (int): Calendar year for which to list metric names (e.g. ``2007``).

    Returns:
        List[str]: Metric names sorted alphabetically for the requested year.
    """

    return list_metrics_for_year(year)


@_make_tool
def fetch_metric_value_tool(year: int, category: str, metric_name: str) -> float:
    """Retrieve a single metric value from the database.

    Args:
        year (int): Calendar year (e.g. ``2006``).
        category (str): Metric category, case-insensitive (e.g. ``"Equity"``).
        metric_name (str): Exact metric label (e.g. ``"AOCE"``).

    Returns:
        float: Numeric value in millions of USD.
    """

    return fetch_metric_value(year, category, metric_name)


@_make_tool
def fetch_equity_metrics_tool(year: int) -> Dict[str, float]:
    """Return *all* Equity-category metrics for a given year.

    Args:
        year (int): Calendar year (e.g. ``2007``).

    Returns:
        Dict[str, float]: Mapping from metric name to value (millions USD).
    """

    return fetch_equity_metrics(year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> int:
    """Calculate the rounded percentage change between two values.

    Args:
        old_value (float): Baseline figure.
        new_value (float): Comparison figure.

    Returns:
        int: Rounded percentage change (positive for increase, negative for decrease).
    """

    return calculate_percentage_change(old_value, new_value)


# ---------------------------- Distractor tools ---------------------------- #

@_make_tool
def fetch_revenue_tool(year: int) -> float:
    """Return the Revenue figure for a given year (distractor tool).

    Args:
        year (int): Calendar year.

    Returns:
        float: Revenue in millions of USD.
    """

    return fetch_revenue(year)


@_make_tool
def fetch_net_income_tool(year: int) -> float:
    """Return the Net Income figure for a given year (distractor tool).

    Args:
        year (int): Calendar year.

    Returns:
        float: Net income in millions of USD.
    """

    return fetch_net_income(year)


###############################################################################
# Agent construction helper                                                    #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to the financial tool-set.

    Args:
        model_name (str, optional): Chat model identifier. Defaults to OpenAI's GPT-3.5-Turbo.
        api_key (str, optional): Provider API key.
        api_base (str, optional): Override for the provider base URL.

    Returns:
        ToolCallingAgent: Configured agent ready for use.
    """

    tool_objs: List[Tool] = [
        list_available_years_tool,
        list_metric_categories_tool,
        list_metrics_for_year_tool,
        fetch_metric_value_tool,
        fetch_equity_metrics_tool,
        calculate_percentage_change_tool,
        fetch_revenue_tool,
        fetch_net_income_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                              #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the financial QA task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider.")
    parser.add_argument("--api_base", default=None, help="Custom API base URL, if any.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
