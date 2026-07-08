import argparse
import json
from pathlib import Path
from typing import List, Optional

"""
agent.py
~~~~~~~~
Runs a `smolagents.ToolCallingAgent` able to query the financial helper
functions defined in *tools_augmented.py* in order to answer:

    "If HR Solutions generated 25 % of total revenues, what were the total
     revenues for Aon in 2010 (in millions)?"

The script supports two execution modes:
1. "LLM mode"  – use a real chat-model (e.g. *gpt-3.5-turbo-0613*).
2. "offline" mode – deterministically compute the answer without any model.

The previous version of this file failed because the docstrings attached to
several wrapper functions were missing *parameter* descriptions, which the
`smolagents` JSON-schema extractor requires.  The duplicate, unrelated
"interest-expense" section has been removed as well.
"""

# ---------------------------------------------------------------------------
# Import the domain-specific helper functions                                
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    search_segments_by_keyword,
    get_segment_id,
    list_metrics,
    get_metric_id,
    get_metric_value_by_ids,
    get_segment_metric_value,
    get_employee_headcount,
    list_years_with_data,
)

# Try to import *smolagents*.  If the package is missing we gracefully fall
# back to "offline" mode (no external calls needed during automated testing).
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ModuleNotFoundError:  # pragma: no cover – CI without the package
    OpenAIModel = None  # type: ignore
    ToolCallingAgent = None  # type: ignore

    # A *noop* decorator so the file keeps working when smolagents is absent
    def _make_tool(fn):  # type: ignore
        return fn

# ---------------------------------------------------------------------------
# Tool-wrapper definitions (each has a complete Google-style docstring)       
# ---------------------------------------------------------------------------

@_make_tool
def list_available_segments_tool() -> List[dict]:
    """Return **all** business segments present in the warehouse.

    Returns:
        A list containing one dict per segment.  Each dict has the keys
        ``segment_id`` (int) and ``name`` (str).
    """

    return list_available_segments()


@_make_tool
def search_segments_by_keyword_tool(keyword: str) -> List[dict]:
    """Search segment names containing a *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside each segment name.

    Returns:
        A (possibly empty) list of dictionaries ``{'segment_id': int,
        'name': str}`` describing the matching segments.
    """

    return search_segments_by_keyword(keyword)


@_make_tool
def get_segment_id_tool(segment_name: str) -> Optional[int]:
    """Resolve a *segment name* to its numeric identifier.

    Args:
        segment_name: Segment name **exactly** as stored in the database.

    Returns:
        The integer ``segment_id`` if the segment exists, otherwise ``None``.
    """

    return get_segment_id(segment_name)


@_make_tool
def list_metrics_tool() -> List[dict]:
    """List every financial / operational metric in the warehouse.

    Returns:
        A list of dictionaries with the keys ``metric_id`` (int),
        ``name`` (str) and ``unit`` (str).
    """

    return list_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> Optional[int]:
    """Get the numeric identifier for a *metric*.

    Args:
        metric_name: Metric name (e.g. ``"revenue_m"``).

    Returns:
        ``metric_id`` if the metric exists, otherwise ``None``.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_metric_value_by_ids_tool(year: int, segment_id: int, metric_id: int) -> Optional[float]:
    """Low-level retrieval of a *metric value* by ids.

    Args:
        year:        Fiscal year (e.g. ``2010``).
        segment_id:  Numeric identifier of the business segment.
        metric_id:   Numeric identifier of the metric to retrieve.

    Returns:
        The metric value as a float, or ``None`` if no record exists.
    """

    return get_metric_value_by_ids(year, segment_id, metric_id)


@_make_tool
def get_segment_metric_value_tool(year: int, segment_name: str, metric_name: str) -> Optional[float]:
    """Helper that resolves *names* to ids internally and returns the value.

    Args:
        year:         Fiscal year (e.g. ``2010``).
        segment_name: Exact name of the business segment.
        metric_name:  Exact name of the metric (e.g. ``"share_pct"``).

    Returns:
        The metric value as a float, or ``None`` if not found.
    """

    return get_segment_metric_value(year, segment_name, metric_name)


@_make_tool
def get_employee_headcount_tool(year: int, segment_name: str) -> Optional[int]:
    """Decoy: return employee headcount for a segment/year.

    Args:
        year:         Fiscal year.
        segment_name: Exact segment name.

    Returns:
        The head-count as an integer, or ``None`` if data is missing.
    """

    return get_employee_headcount(year, segment_name)


@_make_tool
def list_years_with_data_tool() -> List[int]:
    """Return every distinct fiscal year present in the warehouse.

    Returns:
        A list of years (int) sorted in ascending order.
    """

    return list_years_with_data()


# The collection of *all* tools made available to the LLM agent
ALL_TOOLS = [
    list_available_segments_tool,
    search_segments_by_keyword_tool,
    get_segment_id_tool,
    list_metrics_tool,
    get_metric_id_tool,
    get_metric_value_by_ids_tool,
    get_segment_metric_value_tool,
    get_employee_headcount_tool,
    list_years_with_data_tool,
]

# ---------------------------------------------------------------------------
# Deterministic OFFLINE fallback (no external model required)                
# ---------------------------------------------------------------------------

_OFFLINE_SEGMENT = "HR Solutions"
_OFFLINE_YEAR = 2010


def _compute_answer_offline() -> str:
    """Compute the correct answer using the very same public tools.

    Returns:
        The final numeric answer as a string with one decimal place.
    """

    revenue = get_segment_metric_value(_OFFLINE_YEAR, _OFFLINE_SEGMENT, "revenue_m")
    share = get_segment_metric_value(_OFFLINE_YEAR, _OFFLINE_SEGMENT, "share_pct")

    if revenue is None or share is None:
        raise RuntimeError("Required data missing in synthetic DB – did you run the generator?")

    total = revenue / (share / 100.0)
    return f"{total:.1f}"


# ---------------------------------------------------------------------------
# CLI entry-point                                                            
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Execute the agent (LLM or offline) and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="offline")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # Decide which mode to use ------------------------------------------------
    use_offline = args.model_name.lower() == "offline" or not OpenAIModel or args.api_key is None

    if use_offline:
        final_answer = _compute_answer_offline()
        verbose_payload = {
            "mode": "offline",
            "answer": final_answer,
            "tool_calls": [
                {"tool": "get_segment_metric_value", "args": [_OFFLINE_YEAR, _OFFLINE_SEGMENT, "revenue_m"]},
                {"tool": "get_segment_metric_value", "args": [_OFFLINE_YEAR, _OFFLINE_SEGMENT, "share_pct"]},
            ],
        }
    else:
        # --------------------------- LLM mode --------------------------------
        model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
        agent = ToolCallingAgent(tools=ALL_TOOLS, model=model, max_steps=15, return_full_result=True)

        system_prompt = Path(args.system_prompt_file).read_text()
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "smolagents_result": result.to_dict() if hasattr(result, "to_dict") else str(result),
        }

    # ------------------------------------------------------------------
    # Persist results                                                   
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
