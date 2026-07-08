import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – installed in the evaluation VM
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years,
    get_segment_id,
    list_segment_aliases,
    get_metric_id,
    list_available_metrics,
    get_metric_value,
    collect_metric_over_years,
    compute_average,
    get_employee_count,  # distraction – deliberately exposed
)

###############################################################################
# 1️⃣  Wrap every low-level python function into a *smolagents* Tool object   #
###############################################################################

@_make_tool
def list_years_tool(start_year: int, end_year: int) -> List[int]:
    """Return the inclusive list of calendar years.

    Args:
        start_year: First year in the range (inclusive).
        end_year:   Last year in the range (inclusive).

    Returns:
        A list containing every year from *start_year* to *end_year*.
    """
    return list_years(start_year, end_year)


@_make_tool
def get_segment_id_tool(name_or_alias: str) -> int:
    """Translate a segment label to its internal identifier.

    Args:
        name_or_alias: Canonical segment name (e.g. "Space Systems") **or** one
            of its aliases (e.g. "Space").

    Returns:
        Internal numeric id used inside the database.
    """
    return get_segment_id(name_or_alias)


@_make_tool
def list_segment_aliases_tool(segment_name: str) -> List[str]:
    """List all aliases for a given canonical segment name.

    Args:
        segment_name: Canonical segment name – *not* an alias.

    Returns:
        Every alias recorded for *segment_name* (could be an empty list).
    """
    return list_segment_aliases(segment_name)


@_make_tool
def get_metric_id_tool(metric_code_or_name: str) -> int:
    """Return the internal id of a metric.

    Args:
        metric_code_or_name: Either the short code (e.g. "OP") or the full
            name (e.g. "operating_profit").

    Returns:
        Numeric id of the metric.
    """
    return get_metric_id(metric_code_or_name)


@_make_tool
def list_available_metrics_tool() -> List[dict]:
    """Return metadata for every metric present in the database.

    Returns:
        A list where each item is a dict with keys ``id``, ``code``, ``name``
        and ``unit``.
    """
    return list_available_metrics()


@_make_tool
def get_metric_value_tool(segment_label: str, year: int, metric_code_or_name: str) -> float:
    """Return a single numeric metric value.

    Args:
        segment_label: Canonical segment name or one of its aliases.
        year:          Calendar year.
        metric_code_or_name: Metric code ("OP") or full name ("operating_profit").

    Returns:
        Numeric value of the requested metric.
    """
    return get_metric_value(segment_label, year, metric_code_or_name)


@_make_tool
def collect_metric_over_years_tool(segment_label: str, metric_code_or_name: str, years: List[int]) -> List[float]:
    """Return the values of a metric for multiple years.

    Args:
        segment_label: Canonical segment name or an alias.
        metric_code_or_name: Metric code or name.
        years: The list of calendar years of interest.

    Returns:
        A list of metric values in the *same* order as ``years``.
    """
    return collect_metric_over_years(segment_label, metric_code_or_name, years)


@_make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Calculate the arithmetic mean of supplied numbers.

    Args:
        numbers: List of numeric values. ``None`` entries are ignored.

    Returns:
        The arithmetic mean of the non-null entries.
    """
    return compute_average(numbers)


@_make_tool
def get_employee_count_tool(segment_label: str, year: int) -> int:
    """Return employee head-count.  (Not needed for the target task – distraction.)

    Args:
        segment_label: Canonical segment name or alias.
        year: Calendar year.

    Returns:
        Employee count as an integer.
    """
    return get_employee_count(segment_label, year)

###############################################################################
# 2️⃣  Helper to build a ready-to-run ToolCallingAgent                      #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our toolbox."""

    tool_objects: List[Tool] = [
        list_years_tool,
        get_segment_id_tool,
        list_segment_aliases_tool,
        get_metric_id_tool,
        list_available_metrics_tool,
        get_metric_value_tool,
        collect_metric_over_years_tool,
        compute_average_tool,
        get_employee_count_tool,  # intentionally noisy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,        # ample budget for this problem
        verbosity_level=2,   # emit intermediate reasoning and tool calls
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                      #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Space-Systems QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read the system prompt text
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Instantiate and run the tool-calling agent
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = str(run_result.output).strip()

    # ---------------------------------------------------------------------
    # 3️⃣  Persist both the concise and verbose outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "final_answer": final_answer,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
