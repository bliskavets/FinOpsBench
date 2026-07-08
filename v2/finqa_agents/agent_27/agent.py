import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# smolagents imports – lightweight wrapper around OpenAI-style chat models
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – smolagents is supplied in eval env
    raise ImportError(
        "The 'smolagents' package is required for this script to run. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_year_id,
    get_metric_value,
    get_metric_value_by_name,
    get_segment_metric_value,
    compute_difference,
    format_as_percentage,
)

###############################################################################
# Each function exposed to the agent **must** have a Google-style docstring   #
# that explicitly documents every parameter.  The smolagents JSON-schema      #
# builder is strict about this – missing descriptions will raise an error.    #
###############################################################################


@_tool
def list_available_metrics_tool() -> List[str]:
    """Return the list of all metric names stored in the synthetic database.

    Returns:
        list[str]:
            A list containing every entry in ``metrics.name`` (e.g.,
            ``['gross_profit_margin', 'operating_profit_margin_adj', ...]``).
    """

    return list_available_metrics()


@_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a human-readable metric name into its internal ``metric_id``.

    Args:
        metric_name (str):
            The exact value from ``metrics.name`` (for example,
            ``'operating_profit_margin_adj'``).

    Returns:
        int: The surrogate key stored in ``metrics.metric_id``.
    """

    return get_metric_id(metric_name)


@_tool
def get_year_id_tool(year: int) -> int:
    """Convert a calendar year to the corresponding ``year_id`` in the DB.

    Args:
        year (int):
            Four-digit calendar year (e.g., ``2016``).

    Returns:
        int: The internal identifier taken from ``years.year_id``.
    """

    return get_year_id(year)


@_tool
def get_metric_value_tool(metric_id: int, year_id: int) -> float:
    """Fetch the numeric value for a given ``metric_id``/``year_id`` pair.

    Args:
        metric_id (int):
            Identifier previously obtained via :pyfunc:`get_metric_id_tool`.
        year_id (int):
            Identifier previously obtained via :pyfunc:`get_year_id_tool`.

    Returns:
        float: The raw numeric value stored in ``metric_values.value``.
    """

    return get_metric_value(metric_id, year_id)


@_tool
def get_metric_value_by_name_tool(metric_name: str, year: int) -> float:
    """Shortcut that combines metric and year look-ups in one call.

    Args:
        metric_name (str):
            Human-readable metric name (e.g., ``'operating_profit_margin_adj'``).
        year (int):
            Calendar year (e.g., ``2015``).

    Returns:
        float: The requested numeric value.
    """

    return get_metric_value_by_name(metric_name, year)


@_tool
def get_segment_metric_value_tool(segment_name: str, metric_name: str, year: int) -> float:
    """Return a metric value for a specific business *segment* (mostly noise).

    Args:
        segment_name (str):
            Name of the business segment (e.g., ``'North America'``).
        metric_name (str):
            Metric name (e.g., ``'revenue'``).
        year (int):
            Calendar year.

    Returns:
        float: Numeric value stored in ``segment_metric_values.value``.
    """

    return get_segment_metric_value(segment_name, metric_name, year)


@_tool
def compute_difference_tool(later_value: Union[int, float], earlier_value: Union[int, float]) -> float:
    """Compute *later_value − earlier_value* rounded to one decimal place.

    Args:
        later_value (float | int):
            Numeric value from the later year.
        earlier_value (float | int):
            Numeric value from the earlier year.

    Returns:
        float: The rounded difference.
    """

    return compute_difference(later_value, earlier_value)


@_tool
def format_as_percentage_tool(value: Union[int, float]) -> str:
    """Format a number with one decimal place followed by a percent sign.

    Args:
        value (float | int): Numeric value (e.g., ``1.6``).

    Returns:
        str: Formatted percentage string (e.g., ``'1.6%'``).
    """

    return format_as_percentage(value)


# ---------------------------------------------------------------------------
# Collect the Tool objects so we can register them with the agent easily.
# ---------------------------------------------------------------------------
_TOOL_OBJECTS = [
    list_available_metrics_tool,
    get_metric_id_tool,
    get_year_id_tool,
    get_metric_value_tool,
    get_metric_value_by_name_tool,
    get_segment_metric_value_tool,
    compute_difference_tool,
    format_as_percentage_tool,
]


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a :class:`smolagents.ToolCallingAgent` wired to our tools.

    Args:
        model_name (str): Chat-model ID (e.g., ``'gpt-3.5-turbo-0613'``).
        api_key (str | None): API key for the model provider (if required).
        api_base (str | None): Override for the base URL (Azure/Ollama/etc.).

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=10,         # guardrail against infinite loops
        verbosity_level=20,   # include tool traces in the verbose payload
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple launcher function
    """Run the LLM-powered agent and persist its answer & verbose trace."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use via smolagents/OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL override (for Azure/Ollama/etc.)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs for evaluator consumption
    Path(args.output).write_text(final_answer)

    try:
        verbose_obj = agent_result.model_dump()  # type: ignore[attr-defined]
    except Exception:  # pylint: disable=broad-except
        verbose_obj = {"output": agent_result.output, "messages": str(agent_result.messages)}

    Path(args.output_verbose).write_text(json.dumps(verbose_obj, indent=2))


if __name__ == "__main__":
    main()
