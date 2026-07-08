import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

###############################################################################
# External dependency: smolagents (light-weight agentic framework)
###############################################################################
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

###############################################################################
# Domain-specific Python callables coming from our augmented toolset
###############################################################################
from tools_augmented import (
    get_reports_for_year,
    is_report_consolidated,
    list_metric_names,
    get_metric_value,
    get_weighted_average_coupon,
    get_effective_avg_after_swaps,
    compute_difference,
    # Decoys – intentionally exported to enlarge the search space
    get_average_duration,
    get_weighted_avg_coupon_local_currency,
    get_effective_avg_before_swaps,
)

###############################################################################
# 1️⃣  Wrap the above callables as *smolagents* tools with docstrings that
#     satisfy the JSON-schema extractor (each arg **must** be documented).
###############################################################################


@make_tool
def get_reports_for_year_tool(year: int, consolidated_only: bool = False) -> List[Dict[str, Any]]:
    """Return all financial reports for a given fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. ``2012``).
        consolidated_only: If ``True`` – filter the result set to consolidated
            entity reports only.

    Returns:
        A list of dictionaries, each with keys ``id``, ``entity`` and
        ``is_consolidated``.
    """
    return get_reports_for_year(year, consolidated_only)


@make_tool
def is_report_consolidated_tool(report_id: int) -> bool:
    """Check whether a specific report is consolidated.

    Args:
        report_id: Primary-key identifier of the report whose consolidation
            status you want to know.

    Returns:
        ``True`` if the report is consolidated, otherwise ``False``.
    """
    return is_report_consolidated(report_id)


@make_tool
def list_metric_names_tool() -> List[str]:
    """List all metric names present in the metrics dictionary table.

    Returns:
        Alphabetically-sorted list of metric names (strings).
    """
    return list_metric_names()


@make_tool
def get_metric_value_tool(report_id: int, metric_name: str) -> float:
    """Fetch an arbitrary numeric metric for a given report.

    Args:
        report_id: Identifier of the report you are interested in.
        metric_name: Exact metric name, e.g. ``"weighted_avg_coupon"``.

    Returns:
        Numeric value (float) stored for that metric within the report.
    """
    return get_metric_value(report_id, metric_name)


@make_tool
def get_weighted_average_coupon_tool(report_id: int) -> float:
    """Return the weighted-average coupon for the specified report.

    Args:
        report_id: Identifier of the report.

    Returns:
        Weighted-average coupon rate expressed as a percentage (float).
    """
    return get_weighted_average_coupon(report_id)


@make_tool
def get_effective_avg_after_swaps_tool(report_id: int) -> float:
    """Return the effective average borrowing rate *after swaps*.

    Args:
        report_id: Identifier of the report.

    Returns:
        Effective average borrowing rate expressed as a percentage (float).
    """
    return get_effective_avg_after_swaps(report_id)


@make_tool
def compute_difference_tool(higher_rate: float, lower_rate: float) -> float:
    """Compute the positive one-decimal difference between two rates.

    Args:
        higher_rate: The larger of the two rates (percentage value).
        lower_rate: The smaller of the two rates (percentage value).

    Returns:
        Positive difference ``higher_rate – lower_rate`` rounded to one decimal
        place.
    """
    return compute_difference(higher_rate, lower_rate)

###############################################################################
# Decoy helpers – exported to increase branching factor for the agent
###############################################################################


@make_tool
def get_average_duration_tool(report_id: int) -> float:
    """Return the *average_duration* metric (irrelevant to the core task).

    Args:
        report_id: Identifier of the report.

    Returns:
        Average duration value (float) – purely distracting information.
    """
    return get_average_duration(report_id)


@make_tool
def get_weighted_avg_coupon_local_currency_tool(report_id: int) -> float:
    """Return the coupon rate expressed in local currency (decoy).

    Args:
        report_id: Identifier of the report.

    Returns:
        Coupon rate in local currency as a float.
    """
    return get_weighted_avg_coupon_local_currency(report_id)


@make_tool
def get_effective_avg_before_swaps_tool(report_id: int) -> float:
    """Return the borrowing rate *before* swaps (decoy).

    Args:
        report_id: Identifier of the report.

    Returns:
        Borrowing rate before swaps as a percentage (float).
    """
    return get_effective_avg_before_swaps(report_id)

###############################################################################
# 2️⃣  Build the ToolCallingAgent – this wires the tools to the LLM model
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ready-to-use *ToolCallingAgent*.

    Args:
        model_name: Identifier of the chat model to use.
        api_key: API key for the provider (if required).
        api_base: Alternative base URL (useful for Azure / local gateways).

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    toolset = [
        # Core tools – sufficient for the optimal plan
        get_reports_for_year_tool,
        is_report_consolidated_tool,
        list_metric_names_tool,
        get_metric_value_tool,
        get_weighted_average_coupon_tool,
        get_effective_avg_after_swaps_tool,
        compute_difference_tool,
        # Decoys
        get_average_duration_tool,
        get_weighted_avg_coupon_local_currency_tool,
        get_effective_avg_before_swaps_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity helps debugging
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Utility: make the agent's message log JSON-serialisable
###############################################################################

def _serialise(obj: Any) -> Any:
    """Recursively convert *obj* into JSON-serialisable primitives."""
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_serialise(v) for v in obj]
    if hasattr(obj, "model_dump"):
        return _serialise(obj.model_dump())  # pydantic v2
    if hasattr(obj, "dict"):
        return _serialise(obj.dict())        # pydantic v1
    return str(obj)

###############################################################################
# 4️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – imperative style fine
    """Run the agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool-call log")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Read the system prompt from disk
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2. Build agent & run it
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # ------------------------------------------------------------------
    # 3. Persist outputs (answer + verbose JSON with tool calls)
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": _serialise(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
