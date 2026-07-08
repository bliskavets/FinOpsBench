import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation environment will provide the lib
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our *real* tool implementations)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_names,
    list_aliases_for_metric,
    resolve_to_metric_id,
    get_value_by_metric_id,
    get_metric_value,
    compute_ratio,
)

###############################################################################
# Tool wrappers – expose the helpers to the LLM with *well-formed* docstrings
###############################################################################


@_tool
def list_all_metric_names_tool() -> List[str]:
    """Return the complete list of **canonical** metric names stored in the warehouse."""

    return list_all_metric_names()


@_tool
def list_aliases_for_metric_tool(metric_name: str) -> List[str]:
    """List every alias that refers to the given canonical metric name.

    Args:
        metric_name: The **canonical** metric name (case-insensitive).

    Returns:
        A list of alias strings that can be used interchangeably with the
        canonical name when querying the warehouse.
    """

    return list_aliases_for_metric(metric_name)


@_tool
def resolve_to_metric_id_tool(name_or_alias: str) -> int:
    """Resolve a metric *name* **or** *alias* to its internal ``metric_id``.

    Args:
        name_or_alias: Either a canonical metric name **or** any of its aliases.

    Returns:
        The numeric ``metric_id`` used as a primary key inside the database.
    """

    mid = resolve_to_metric_id(name_or_alias)
    if mid is None:
        raise ValueError(f"Cannot resolve '{name_or_alias}' to a metric id.")
    return mid


@_tool
def get_value_by_metric_id_tool(year: int, metric_id: int) -> float:
    """Retrieve a metric value by *year* and *metric_id*.

    Args:
        year: Calendar / fiscal year (e.g. ``2003``).
        metric_id: Internal numeric identifier obtained from
            ``resolve_to_metric_id_tool``.

    Returns:
        The metric's numeric value for the specified year.
    """

    return get_value_by_metric_id(year, metric_id)


@_tool
def get_metric_value_tool(year: int, name_or_alias: str) -> float:
    """Convenience wrapper that fetches a metric value via name *or* alias.

    Args:
        year: Calendar / fiscal year (e.g. ``2003``).
        name_or_alias: Either the canonical metric name or an alias.

    Returns:
        The metric's numeric value for the specified year.
    """

    return get_metric_value(year, name_or_alias)


@_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 3) -> str:
    """Compute ``numerator / denominator`` and format the result.

    Args:
        numerator: The value to be placed in the *numerator*.
        denominator: The value to be placed in the *denominator*.
        precision: Number of decimal places to keep (default ``3``).

    Returns:
        The ratio as a string with trailing zeros stripped – e.g. ``"1.5"``.
    """

    return compute_ratio(numerator, denominator, precision)

###############################################################################
# Build the agent – wire tools + LLM model
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ``ToolCallingAgent`` wired with our finance tools.

    Args:
        model_name: The chat-model identifier understood by *smolagents*.
        api_key: OpenAI API key (optional, can be supplied via env var).
        api_base: Custom base URL for self-hosted / proxied deployments.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        list_all_metric_names_tool,
        list_aliases_for_metric_tool,
        resolve_to_metric_id_tool,
        get_value_by_metric_id_tool,
        get_metric_value_tool,
        compute_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,         # ample for this relatively simple query
        verbosity_level=1,     # keep the trace compact
        return_full_result=True,
    )

###############################################################################
# CLI entry-point – run the agent on a supplied system prompt
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the LLM agent and persist the answer & verbose trace."""

    parser = argparse.ArgumentParser(description="Run the tool-enhanced financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name")
    parser.add_argument("--api_key", default=None, help="API key (optional; can be set via env var)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file that will contain the reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [repr(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
