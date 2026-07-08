import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – required in eval environment
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    list_available_years,
    get_year_id,
    get_metric_id,
    get_metric_value_by_ids,
    get_metric_value,
    calculate_percentage_change,
    get_dummy_metric_alpha,   # distractor
    convert_to_basis_points,  # distractor
)

###############################################################################
# Each callable must be wrapped with @make_tool so that the LLM can invoke it.
# We ensure that every parameter is documented in the docstring because the
# `smolagents` library extracts argument names and descriptions to build the
# JSON schema; missing descriptions cause runtime failures.
###############################################################################

@make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every metric name stored in the synthetic finance database.

    Returns:
        List[str]: Alphabetically–sorted list of metric names (strings).
    """
    return list_available_metrics()


@make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which data exists in the database.

    Returns:
        List[int]: Sorted list of fiscal years (e.g. ``[2010, 2011, …]``).
    """
    return list_available_years()


@make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a fiscal year into its internal ``year_id``.

    Args:
        year (int): Fiscal year of interest (for example, ``2012``).

    Returns:
        int: Internal identifier used in the database for the supplied year.
    """
    return get_year_id(year)


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric name to its internal ``metric_id``.

    Args:
        metric_name (str): Exact name of the metric (case-insensitive), e.g.
            ``"fair_value_per_share"``.

    Returns:
        int: Internal identifier corresponding to the metric name.
    """
    return get_metric_id(metric_name)


@make_tool
def get_metric_value_by_ids_tool(year_id: int, metric_id: int) -> float:
    """Retrieve the numeric value stored for a given *(year_id, metric_id)*.

    Args:
        year_id (int): Identifier representing the fiscal year.
        metric_id (int): Identifier representing the financial metric.

    Returns:
        float: Numeric value stored in the database for the pair.
    """
    return get_metric_value_by_ids(year_id, metric_id)


@make_tool
def get_metric_value_tool(year: int, metric_name: str) -> float:
    """Convenience helper that wraps the two-step lookup in one call.

    Args:
        year (int): Fiscal year (e.g. ``2013``).
        metric_name (str): Name of the metric (e.g. ``"fair_value_per_share"``).

    Returns:
        float: Numeric value of the requested metric for the specified year.
    """
    return get_metric_value(year, metric_name)


@make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Starting value (denominator in the calculation).
        new_value (float): Ending value (numerator in the calculation).

    Returns:
        str: Percentage change rounded to the nearest whole percent, expressed
        as a string with a percent sign (e.g. ``"-19%"``).
    """
    return calculate_percentage_change(old_value, new_value)

# -------------------------- Distractor utilities --------------------------- #

@make_tool
def get_dummy_metric_alpha_tool(year: int) -> float:
    """Return the synthetic **dummy_metric_alpha** for a given year.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Irrelevant dummy value; included to increase the action space.
    """
    return get_dummy_metric_alpha(year)


@make_tool
def convert_to_basis_points_tool(percentage_value: float) -> float:
    """Convert a percentage to basis points (1% → 100 bps).

    Args:
        percentage_value (float): Percentage value to convert (e.g. ``1.5``).

    Returns:
        float: Corresponding value in basis points (e.g. ``150.0``).
    """
    return convert_to_basis_points(percentage_value)


# ---------------------------------------------------------------------------
# Helper for building a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (str | None): OpenAI API key.  If ``None``, smolagents will fall back to
            the ``OPENAI_API_KEY`` environment variable.
        api_base (str | None): Optional base URL (useful for Azure-hosted endpoints).

    Returns:
        ToolCallingAgent: Configured agent ready to execute.
    """
    tool_objects: List[Tool] = [
        list_available_metrics_tool,
        list_available_years_tool,
        get_year_id_tool,
        get_metric_id_tool,
        get_metric_value_by_ids_tool,
        get_metric_value_tool,
        calculate_percentage_change_tool,
        get_dummy_metric_alpha_tool,    # distractor
        convert_to_basis_points_tool,   # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,          # optimal plan needs ~3–4 steps
        verbosity_level=20,    # include tool calls in verbose log
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – procedural CLI
    """Run the tool-calling agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool-calling abilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if env var is set)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt from disk
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent and execute
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
