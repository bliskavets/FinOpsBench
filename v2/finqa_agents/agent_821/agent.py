import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – will be present in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_metric_alias,
    get_metric_id,
    list_years_for_metric,
    get_metric_value,
    compute_average,
    list_metrics,
    get_random_metric_value,
)

###############################################################################
# Tool wrappers exposed to the language model
###############################################################################


@_make_tool
def resolve_metric_alias_tool(alias: str) -> str:
    """Return the canonical metric name corresponding to *alias*.

    Args:
        alias: Metric alias such as "income_tax_benefit_realized".

    Returns:
        The canonical (human-readable) metric name stored in the database,
        e.g. "income tax benefit realized".
    """

    return resolve_metric_alias(alias)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal numeric id for *metric_name*.

    Args:
        metric_name: Canonical metric name returned by
            ``resolve_metric_alias_tool`` (e.g. "income tax benefit realized").

    Returns:
        Integer primary-key id of the metric in the database.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List fiscal years that have a value recorded for *metric_id*.

    Args:
        metric_id: Numeric id of the metric obtained from
            ``get_metric_id_tool``.

    Returns:
        A list of fiscal years (ascending order) that contain a value for the
        specified metric.
    """

    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_value_tool(year: int, metric_id: int) -> float:
    """Fetch the numeric value for (*year*, *metric_id*).

    Args:
        year: Fiscal year of interest (e.g. 2018).
        metric_id: Numeric metric id.

    Returns:
        The value of the metric for the given year.
    """

    return get_metric_value(year, metric_id)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values*.

    Args:
        values: List of numeric values.

    Returns:
        Arithmetic mean of the input values.
    """

    return compute_average(values)


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return a list of all canonical metric names available.

    Returns:
        List of metric names in alphabetical order.
    """

    return list_metrics()


@_make_tool
def get_random_metric_value_tool(year: int) -> Tuple[str, float]:
    """Return a random (metric_name, value) pair for *year*.

    This is primarily a *distraction* tool and is not required for the optimal
    solution path.

    Args:
        year: Fiscal year to sample from.

    Returns:
        A tuple of (metric_name, value) randomly selected for the specified
        year.
    """

    return get_random_metric_value(year)


###############################################################################
# Helper – factory that wires up a ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent with our tools."""

    tool_objects = [
        resolve_metric_alias_tool,
        get_metric_id_tool,
        list_years_for_metric_tool,
        get_metric_value_tool,
        compute_average_tool,
        list_metrics_tool,
        get_random_metric_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call history will be stored",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat-model name to use (passed through to smolagents)",
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist results (plain answer + verbose trace)
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
