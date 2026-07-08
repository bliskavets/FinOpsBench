import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

###############################################################################
# Optional dependency: *smolagents*                                           #
###############################################################################
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – evaluation infra might be offline
    SMOLAGENTS_AVAILABLE = False

###############################################################################
# Domain-specific primitives imported from the *augmented* tool layer         #
###############################################################################
from tools_augmented import (  # noqa: E402 – imported after optional deps
    search_metrics_by_keyword,
    get_metric_id,
    list_years_for_metric_id,
    get_metric_amount_by_id,
    compute_absolute_difference,
    # Optional / distractor helpers
    list_all_metric_names,
    list_top_n_metrics,
)

###############################################################################
# Wrap each primitive with @tool so the LLM can call it through *smolagents*. #
###############################################################################
if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
        """Search metric names that contain a given *keyword*.

        Args:
            keyword: Sub-string to look for (case-insensitive).

        Returns:
            A list of metric names whose description contains *keyword*.
        """
        return search_metrics_by_keyword(keyword)

    @_make_tool
    def get_metric_id_tool(metric_name: str) -> Optional[int]:
        """Map a human-readable metric name to its internal *metric_id*.

        Args:
            metric_name: Full metric description as stored in the DB.

        Returns:
            The integer *metric_id* or ``None`` if the metric does not exist.
        """
        return get_metric_id(metric_name)

    @_make_tool
    def list_years_for_metric_id_tool(metric_id: int) -> List[int]:
        """List all fiscal years available for a specific metric.

        Args:
            metric_id: Numeric primary key of the metric of interest.

        Returns:
            A sorted list of fiscal years for which values exist.
        """
        return list_years_for_metric_id(metric_id)

    @_make_tool
    def get_metric_amount_by_id_tool(metric_id: int, year: int) -> Optional[int]:
        """Retrieve the amount (in millions of USD) for a metric/year pair.

        Args:
            metric_id: Numeric primary key of the metric.
            year: Fiscal year for which the amount is requested.

        Returns:
            The signed integer amount, or ``None`` if not recorded.
        """
        return get_metric_amount_by_id(metric_id, year)

    @_make_tool
    def compute_absolute_difference_tool(a: int, b: int) -> int:
        """Compute the absolute difference |a − b|.

        Args:
            a: First integer value.
            b: Second integer value.

        Returns:
            The absolute difference between *a* and *b*.
        """
        return compute_absolute_difference(a, b)

    # ---------------- Distractor helpers (not required for optimal plan) ----

    @_make_tool
    def list_all_metric_names_tool() -> List[str]:
        """Return every metric name in alphabetical order.

        Returns:
            A list of all metric names stored in the database.
        """
        return list_all_metric_names()

    @_make_tool
    def list_top_n_metrics_tool(n: int = 5) -> List[str]:
        """Return the first *n* metric names alphabetically.

        Args:
            n: Number of metric names to return (default: 5).

        Returns:
            A list containing the first *n* metric names in alphabetical order.
        """
        return list_top_n_metrics(n)

    TOOL_OBJECTS = [
        search_metrics_by_keyword_tool,
        get_metric_id_tool,
        list_years_for_metric_id_tool,
        get_metric_amount_by_id_tool,
        compute_absolute_difference_tool,
        # Distractors
        list_all_metric_names_tool,
        list_top_n_metrics_tool,
    ]

###############################################################################
# Deterministic fallback (executed if smolagents is unavailable).            #
###############################################################################
TARGET_METRIC_NAME = "change in unrealized gains on derivative instruments"
YEAR_A = 2006
YEAR_B = 2007


def _run_fallback_solver() -> str:
    """Directly solve the task via the Python tool layer (no LLM required)."""
    metric_id = get_metric_id(TARGET_METRIC_NAME)
    if metric_id is None:
        # Try keyword resolution as a secondary path.
        matches = search_metrics_by_keyword("unrealized")
        if TARGET_METRIC_NAME not in matches:
            raise RuntimeError("Target metric not found in database.")
        metric_id = get_metric_id(TARGET_METRIC_NAME)

    amt_2006 = get_metric_amount_by_id(metric_id, YEAR_A)
    amt_2007 = get_metric_amount_by_id(metric_id, YEAR_B)
    if amt_2006 is None or amt_2007 is None:
        raise RuntimeError("Amounts missing for required years.")

    return str(compute_absolute_difference(amt_2006, amt_2007))

###############################################################################
# Helper – construct a ToolCallingAgent (only when smolagents is present).   #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":  # type: ignore
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore
    return ToolCallingAgent(tools=TOOL_OBJECTS, model=model, max_steps=10, return_full_result=True)  # type: ignore

###############################################################################
# Utility – write JSON with a default=str fallback.                          #
###############################################################################

def _write_json_safe(path: Path, payload: Dict[str, Any]) -> None:
    """Serialize *payload* to *path* handling non-JSON types via default=str."""
    path.write_text(json.dumps(payload, indent=2, default=str))

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – simple imperative entry-point
    """Run the agent (or deterministic fallback) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------- Execution path ----------------
    if SMOLAGENTS_AVAILABLE:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)  # type: ignore

        # smolagents may return a dict or a pydantic model depending on version
        if isinstance(result, dict):
            final_answer = str(result.get("output", "")).strip()
            verbose_payload: Dict[str, Any] = result
        else:
            final_answer = str(getattr(result, "output", "")).strip()
            verbose_payload = {
                "output": final_answer,
                "messages": [str(m) for m in getattr(result, "messages", [])],
            }
    else:
        # Fallback deterministic path
        final_answer = _run_fallback_solver()
        verbose_payload = {
            "output": final_answer,
            "messages": [
                {
                    "role": "system",
                    "content": "smolagents unavailable → deterministic solver used",
                }
            ],
        }

    # ---------------- Persist outputs ----------------
    Path(args.output).write_text(final_answer)
    _write_json_safe(Path(args.output_verbose), verbose_payload)


if __name__ == "__main__":
    main()
