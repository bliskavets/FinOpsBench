import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency:  *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval environment must supply smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic comes from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_metric_alias,
    list_years_for_metric,
    get_metric_value,
    calculate_average,
    fetch_metric_series,
    # Distractors
    list_all_metrics,
    sample_metric_snapshot,
    guess_growth_rate,
)

###############################################################################
#                              TOOL WRAPPERS                                  #
###############################################################################
# NOTE:  the smolagents "@tool" decorator parses the function docstring to
#        build an OpenAI-function schema.  *Every* parameter mentioned in the
#        signature **must** be documented under an "Args:" section (google-style
#        or numpy-style).  Likewise the return value must be documented.
###############################################################################

@_make_tool
def resolve_metric_alias_tool(alias: str) -> int:
    """Resolve a human-readable metric *alias* to its internal identifier.

    Args:
        alias: Any recognised name or synonym for a metric (e.g.
            "net pension cost", "service costs").  Matching is
            case-insensitive.

    Returns:
        The integer *metric_id* that the database uses for this metric.
    """
    return resolve_metric_alias(alias)


@_make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List every year that contains data for *metric_id*.

    Args:
        metric_id: The identifier obtained from ``resolve_metric_alias_tool``.

    Returns:
        A sorted list of calendar years (e.g. ``[2017, 2018, 2019]``).
    """
    return list_years_for_metric(metric_id)


@_make_tool
def get_metric_value_tool(metric_id: int, calendar_year: int) -> float:
    """Retrieve the numeric value of a metric for a specific year.

    Args:
        metric_id: The metric identifier (see ``resolve_metric_alias_tool``).
        calendar_year: Four-digit year (e.g. 2019).

    Returns:
        The metric value expressed in *millions of dollars*.
    """
    return get_metric_value(metric_id, calendar_year)


@_make_tool
def calculate_average_tool(values: List[float]) -> float:
    """Calculate the arithmetic mean of the supplied numbers.

    Args:
        values: A non-empty list of numeric values.

    Returns:
        The average (same units as input values).
    """
    return calculate_average(values)


@_make_tool
def fetch_metric_series_tool(alias: str, start_year: int, end_year: int) -> List[Tuple[int, float]]:
    """Convenience wrapper: fetch a time-series for *alias* between two years.

    Args:
        alias: Human-readable metric alias (e.g. "net pension cost").
        start_year: Inclusive start of the window.
        end_year: Inclusive end of the window.

    Returns:
        A list of ``(year, value)`` tuples ordered by year.
    """
    return fetch_metric_series(alias, start_year, end_year)

# ---------------------------- Distractor tools ----------------------------- #

@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return the canonical names of *all* metrics in the database (distractor).

    Returns:
        A list of metric names sorted alphabetically.
    """
    return list_all_metrics()


@_make_tool
def sample_metric_snapshot_tool(year: int) -> Dict[str, float]:
    """Return values for **every** metric in a single year (exploratory helper).

    Args:
        year: Calendar year whose snapshot should be returned.

    Returns:
        A mapping ``{metric_name: value}`` for the requested year.
    """
    return sample_metric_snapshot(year)


@_make_tool
def guess_growth_rate_tool(alias: str, start_year: int, end_year: int) -> float:
    """Naïve CAGR estimator for a metric (purely a distraction).

    Args:
        alias: Metric alias.
        start_year: First year in the range.
        end_year: Last year in the range.

    Returns:
        The compound annual growth rate (decimal, e.g. 0.05 → 5 %).
    """
    return guess_growth_rate(alias, start_year, end_year)

###############################################################################
#                          AGENT CONSTRUCTION                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to the finance-analysis toolset.

    Args:
        model_name: Chat model identifier (defaults to OpenAI's gpt-3.5-turbo-0613).
        api_key:   API key if required by the backend (pass-through to smolagents).
        api_base:  Optional custom base URL for the provider.

    Returns:
        A configured ``ToolCallingAgent`` ready for execution.
    """
    toolset = [
        resolve_metric_alias_tool,
        list_years_for_metric_tool,
        get_metric_value_tool,
        calculate_average_tool,
        fetch_metric_series_tool,
        # Distractors
        list_all_metrics_tool,
        sample_metric_snapshot_tool,
        guess_growth_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )
    return agent

###############################################################################
#                              CLI WRAPPER                                   #
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Dict[str, Any]]:  # helper
    """Convert smolagents Message objects (or plain dicts/str) to JSON-safe dicts."""
    serialised: List[Dict[str, Any]] = []
    for m in messages:
        if hasattr(m, "model_dump"):
            serialised.append(m.model_dump())  # pydantic Message
        else:
            # Fallback – best-effort stringification
            serialised.append({"message": str(m)})
    return serialised


def main() -> None:
    """Run the agent with the given system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial-QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the model provider")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Construct & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # Prepare verbose payload for debugging / grading
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": _serialise_messages(result.messages),
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()