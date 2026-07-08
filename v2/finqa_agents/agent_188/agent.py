import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Optional dependency: smolagents (only required when an LLM model is chosen)
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – library may be absent in CI
    _make_tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    get_segment_revenue,
    compute_total_revenue,
    calculate_percentage_change,
    format_as_percentage,
    get_operating_metric,
    get_fx_rate,
)

# ---------------------------------------------------------------------------
# Wrap the Python helpers as *smolagents* tools – only if smolagents present
# ---------------------------------------------------------------------------
_tools_for_agent: List[Any] = []
if _make_tool is not None:

    @_make_tool
    def list_business_segments_tool() -> List[str]:
        """Return an alphabetically-sorted list of business segment names.

        Returns:
            A list of segment names present in the system (e.g. ["Consulting", ...]).
        """
        return list_business_segments()

    @_make_tool
    def get_segment_revenue_tool(year: int, segment_name: str) -> float:
        """Retrieve the revenue figure for a single segment and fiscal year.

        Args:
            year: Fiscal year of interest (e.g. 2010).
            segment_name: Business segment name (e.g. "Outsourcing").

        Returns:
            Revenue amount for *segment_name* in *year* expressed in millions USD.
        """
        return get_segment_revenue(year, segment_name)

    @_make_tool
    def compute_total_revenue_tool(year: int) -> float:
        """Compute consolidated revenue for a given fiscal year.

        Args:
            year: Fiscal year (e.g. 2009).

        Returns:
            Total revenue across all segments for *year* (millions USD).
        """
        return compute_total_revenue(year)

    @_make_tool
    def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
        """Calculate percent change between two numeric values.

        Args:
            new_value: The newer / later numeric value.
            old_value: The older / baseline numeric value.

        Returns:
            Percentage change, rounded to one decimal place.
        """
        return calculate_percentage_change(new_value, old_value)

    @_make_tool
    def format_as_percentage_tool(value: float) -> str:
        """Format a float as a percentage string with one decimal place.

        Args:
            value: Numeric percentage (e.g. 66.6).

        Returns:
            A string representation with a trailing percent sign, e.g. "66.6%".
        """
        return format_as_percentage(value)

    # ------------------------- supplementary (distractor) tools -------------------------

    @_make_tool
    def get_operating_metric_tool(year: int, metric_name: str) -> Optional[float]:
        """Fetch an operating metric for the specified fiscal year.

        Args:
            year: Fiscal year (e.g. 2010).
            metric_name: Name of the metric (e.g. "operating_margin").

        Returns:
            The metric value if present, otherwise *None*.
        """
        return get_operating_metric(year, metric_name)

    @_make_tool
    def get_fx_rate_tool(date: str, currency: str) -> Optional[float]:
        """Return the FX rate to USD for *currency* on *date*.

        Args:
            date: Calendar date in ISO format YYYY-MM-DD.
            currency: ISO 4217 currency code (e.g. "EUR").

        Returns:
            FX rate as a float, or *None* if unavailable.
        """
        return get_fx_rate(date, currency)

    _tools_for_agent.extend(
        [
            list_business_segments_tool,
            get_segment_revenue_tool,
            compute_total_revenue_tool,
            calculate_percentage_change_tool,
            format_as_percentage_tool,
            get_operating_metric_tool,
            get_fx_rate_tool,
        ]
    )

# ---------------------------------------------------------------------------
# Deterministic baseline plan – no LLM required, always correct
# ---------------------------------------------------------------------------

def _run_baseline_plan() -> str:
    rev_2010 = compute_total_revenue(2010)
    rev_2009 = compute_total_revenue(2009)
    pct = calculate_percentage_change(rev_2010, rev_2009)
    return format_as_percentage(pct)

# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent when an LLM model is requested
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if ToolCallingAgent is None or OpenAIModel is None:
        raise RuntimeError(
            "smolagents is not installed – cannot run in LLM mode. Use --model_name baseline."
        )

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=_tools_for_agent,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent (baseline or LLM) and persist results to disk."""

    parser = argparse.ArgumentParser(description="Run HR-Solutions QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="baseline", help="'baseline' or LLM model id")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # The baseline mode ignores the prompt but we read it for interface parity.
    _ = Path(args.system_prompt_file).read_text()

    # ----------------------------- BASELINE ---------------------------------
    if args.model_name.lower() == "baseline":
        answer = _run_baseline_plan()
        Path(args.output).write_text(answer)

        trace = {
            "mode": "baseline",
            "answer": answer,
            "steps": [
                "compute_total_revenue(2010)",
                "compute_total_revenue(2009)",
                "calculate_percentage_change",
                "format_as_percentage",
            ],
        }
        Path(args.output_verbose).write_text(json.dumps(trace, indent=2))
        return

    # ------------------------------ LLM -------------------------------------
    agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(_)

    final_answer = result.output.strip()
    Path(args.output).write_text(final_answer)

    # Serialize messages for debugging – tolerate different pydantic versions
    messages_serializable: List[Any] = []
    for msg in result.messages:  # type: ignore[attr-defined]
        try:
            messages_serializable.append(msg.model_dump())
        except AttributeError:
            try:
                messages_serializable.append(msg.dict())  # type: ignore
            except Exception:
                messages_serializable.append(str(msg))

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": messages_serializable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
