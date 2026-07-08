import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependencies – ``smolagents`` must be available in the runtime.
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install it via\n        `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the *augmented* toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_stock_option_grants,
    get_rsu_grants,
    get_annual_fair_value_summary,
    get_annual_metric,
    compute_weighted_average,
    compute_simple_average,
    compute_difference,
    compute_percentage_change,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################
# Each function below is wrapped with @tool so the agent can invoke it via the
# OpenAI tool-calling protocol.  The docstrings follow the Google-style format
# so that *smolagents* can auto-generate a JSON schema for the function.
###############################################################################


@_tool
def get_stock_option_grants_tool(year: int) -> List[Tuple[float, int]]:
    """Fetch *STOCK_OPTION* grant data for a fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. ``2016``).

    Returns:
        A list of tuples ``(fair_value, quantity)`` for every *STOCK_OPTION*
        grant made during the requested year.
    """
    return get_stock_option_grants(year)


@_tool
def get_rsu_grants_tool(year: int) -> List[Tuple[float, int]]:
    """Fetch RSU grant data for a fiscal year (mainly a distractor).

    Args:
        year: Four-digit fiscal year.

    Returns:
        A list of ``(fair_value, quantity)`` tuples for RSU grants in *year*.
    """
    return get_rsu_grants(year)


@_tool
def get_annual_fair_value_summary_tool(year: int) -> float:
    """Return the company-reported weighted-average fair value for *year*.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Weighted-average fair value per stock option (USD).
    """
    return get_annual_fair_value_summary(year)


@_tool
def get_annual_metric_tool(year: int, metric_name: str) -> float:
    """Return the value of an auxiliary annual metric.

    Args:
        year: Four-digit fiscal year.
        metric_name: Name of the metric (e.g. ``"volatility"``).

    Returns:
        The numeric value of the requested metric for the specified year.
    """
    return get_annual_metric(year, metric_name)


@_tool
def compute_weighted_average_tool(values: List[float], weights: List[int]) -> float:
    """Compute a weighted average.

    Args:
        values: Sequence of numbers to average.
        weights: Corresponding weights (same length as *values*).

    Returns:
        The weighted average of *values* using *weights*.
    """
    return compute_weighted_average(values, weights)


@_tool
def compute_simple_average_tool(numbers: List[float]) -> float:
    """Compute an arithmetic mean.

    Args:
        numbers: A non-empty list of numeric values.

    Returns:
        The arithmetic mean of *numbers*.
    """
    return compute_simple_average(numbers)


@_tool
def compute_difference_tool(new_value: float, old_value: float) -> float:
    """Compute a simple difference (``new_value − old_value``).

    Args:
        new_value: The later / updated value.
        old_value: The reference or baseline value.

    Returns:
        The raw difference ``new_value − old_value``.
    """
    return compute_difference(new_value, old_value)


@_tool
def compute_percentage_change_tool(delta: float, baseline: float) -> float:
    """Convert *delta* into a percent change relative to *baseline*.

    Args:
        delta: Absolute change (``new_value − old_value``).
        baseline: The baseline value (*old_value*).

    Returns:
        Percentage change. Positive for an increase, negative for a decrease.
    """
    return compute_percentage_change(delta, baseline)


###############################################################################
#                               AGENT BUILDER                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a *smolagents* ``ToolCallingAgent``.

    Args:
        model_name: Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the chosen LLM provider.
        api_base: Optional override for the API base URL.

    Returns:
        A ready-to-use ``ToolCallingAgent`` wired to our finance toolbox.
    """
    toolset = [
        get_stock_option_grants_tool,
        get_rsu_grants_tool,
        get_annual_fair_value_summary_tool,
        get_annual_metric_tool,
        compute_weighted_average_tool,
        compute_simple_average_tool,
        compute_difference_tool,
        compute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,        # ample for this task
        verbosity_level=20,  # include reasoning traces in verbose output
        return_full_result=True,
    )


###############################################################################
#                               CLI ENTRY-POINT                              #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood preferred by argparse
    """Run the LLM-powered agent and save its answer.

    This script is a thin wrapper around the *smolagents* runtime: it loads the
    system prompt, instantiates the agent, executes it, and persists both the
    final answer and a verbose JSON record of the conversation/tool calls so
    that evaluators can inspect the agent’s reasoning afterwards.
    """

    parser = argparse.ArgumentParser(
        description="Execute the finance QA agent with tool-calling capabilities."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent’s reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Override for the model’s API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Extract outputs
    final_answer = (run_result.output or "").strip()

    verbose_payload = {
        "output": run_result.output,
        "messages": [str(m) for m in getattr(run_result, "messages", [])],
    }

    # 4️⃣  Persist outputs so the evaluation harness can inspect them
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()