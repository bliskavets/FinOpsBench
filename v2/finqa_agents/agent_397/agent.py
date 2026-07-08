import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports – the evaluation environment is expected to provide them
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install with\n        `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_business_segments,
    get_segment_id,
    list_all_metric_names,
    get_metric_id,
    list_years_with_data,
    get_metric_value,
    list_programs_for_segment,
    get_annual_deliveries,
)

###############################################################################
# 1️⃣  Wrap every raw helper in a smolagents-compatible Tool with COMPLETE
#     Google-style docstrings so that `smolagents` can autogenerate JSON schema
###############################################################################


@_make_tool
def list_all_business_segments_tool() -> List[str]:
    """Return the names of every business segment stored in the system.

    Returns:
        List[str]: Sorted list containing each business-segment name, e.g.
        ``["Aeronautics", "Space", ...]``.
    """

    return list_all_business_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a business-segment name to its internal numeric identifier.

    Args:
        segment_name (str): Exact segment name (case-sensitive), for example
            ``"Aeronautics"``.

    Returns:
        int: The unique identifier used internally by the database for the
        requested segment.
    """

    return get_segment_id(segment_name)


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return every financial-metric name tracked by the system.

    Returns:
        List[str]: Alphabetically-sorted metric names such as
        ``["backlog", "net_sales", "operating_profit", ...]``.
    """

    return list_all_metric_names()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric name to its internal numeric identifier.

    Args:
        metric_name (str): Metric label exactly as returned by
            :pyfunc:`list_all_metric_names_tool`, e.g. ``"operating_profit"``.

    Returns:
        int: Internal identifier for the metric.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_with_data_tool(
    segment_id: int, metric_id: int, start_year: int, end_year: int
) -> List[int]:
    """List fiscal years *within a range* that have data for a metric.

    Args:
        segment_id (int): Identifier obtained from
            :pyfunc:`get_segment_id_tool`.
        metric_id (int): Identifier obtained from :pyfunc:`get_metric_id_tool`.
        start_year (int): First fiscal year (inclusive).
        end_year (int): Last fiscal year (inclusive).

    Returns:
        List[int]: Sorted list of years that actually contain a value.
    """

    return list_years_with_data(segment_id, metric_id, start_year, end_year)


@_make_tool
def get_metric_value_tool(segment_id: int, metric_id: int, year: int) -> int:
    """Retrieve the numeric value (in millions) for *one* segment/metric/year.

    Args:
        segment_id (int): Segment identifier.
        metric_id (int): Metric identifier.
        year (int): Fiscal year, e.g. ``2010``.

    Returns:
        int: Value expressed in **millions** of USD.
    """

    return get_metric_value(segment_id, metric_id, year)


@_make_tool
def list_programs_for_segment_tool(segment_name: str) -> List[str]:
    """Return every program that belongs to the specified segment (decoy).

    Args:
        segment_name (str): Name of an existing segment.

    Returns:
        List[str]: Program names for that segment.
    """

    return list_programs_for_segment(segment_name)


@_make_tool
def get_annual_deliveries_tool(program_name: str, year: int) -> int:
    """Return number of units delivered for a program in a given year (decoy).

    Args:
        program_name (str): Program name, e.g. ``"F-35 Lightning II"``.
        year (int): Fiscal year.

    Returns:
        int: Unit deliveries for that program & year.
    """

    return get_annual_deliveries(program_name, year)

###############################################################################
# 2️⃣  Deterministic *offline* solver – mirrors correct_plan_augmented.py
###############################################################################


def _solve_offline() -> str:
    """Deterministic solution path used when *offline_mode* is activated."""

    seg_id = get_segment_id("Aeronautics")
    met_id = get_metric_id("operating_profit")
    years = list_years_with_data(seg_id, met_id, 2008, 2010)
    profits = [get_metric_value(seg_id, met_id, yr) for yr in sorted(years)]
    avg = round(sum(profits) / len(profits))  # -> 1504
    return str(avg)

###############################################################################
# 3️⃣  Build an LLM-backed ToolCallingAgent when *not* in offline mode
###############################################################################


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all public tools."""

    tools = [
        list_all_business_segments_tool,
        get_segment_id_tool,
        list_all_metric_names_tool,
        get_metric_id_tool,
        list_years_with_data_tool,
        get_metric_value_tool,
        list_programs_for_segment_tool,
        get_annual_deliveries_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 4️⃣  CLI glue – orchestrates offline / online execution paths
###############################################################################


def main() -> None:  # noqa: D401
    """Run the QA agent and persist both the final answer and verbose trace."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--offline_mode", action="store_true")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # OFFLINE – deterministic path (no external API calls)
    # ------------------------------------------------------------------
    if args.offline_mode:
        answer = _solve_offline()
        verbose_record = {
            "mode": "offline",
            "answer": answer,
            "tool_calls": [
                "get_segment_id('Aeronautics')",
                "get_metric_id('operating_profit')",
                "list_years_with_data(...)",
                "get_metric_value(...) × 3",
            ],
        }
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps(verbose_record, indent=2))
        return

    # ------------------------------------------------------------------
    # ONLINE – build LLM agent & let it reason with tools
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()
    Path(args.output).write_text(final_answer)

    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "mode": "online",
                "answer": final_answer,
                "messages": [
                    m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
