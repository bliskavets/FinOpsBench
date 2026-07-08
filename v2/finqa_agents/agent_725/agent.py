import argparse
import json
from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# Optional import of smolagents.  The file **must** remain runnable even when
# the package is unavailable (e.g. in an offline CI environment).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – deterministic fallback will be used
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific logic implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    get_available_years_for_metric,
    filter_years_between,
    get_metric_amount,
    compute_arithmetic_mean,
    get_macro_indicator_value,   # noise / distraction
    get_project_capex,           # noise / distraction
)

###############################################################################
# smolagents Tool wrappers (only defined when the lib is present).  Each
# wrapper has a GOOGLE-STYLE docstring so that *smolagents* can produce a JSON
# schema from the signature + docstring.
###############################################################################
if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_all_metrics_tool() -> List[str]:
        """Return the names of all financial metrics stored in the database.

        Returns:
            List[str]: A list with every metric name, e.g. ``["cash_flow", "revenue", ...]``.
        """
        return list_all_metrics()

    @_make_tool
    def get_available_years_for_metric_tool(metric: str) -> List[int]:
        """List the fiscal years that contain values for *metric*.

        Args:
            metric (str): The metric whose available years you need, e.g. ``"cash_flow"``.

        Returns:
            List[int]: Sorted list of years for which *metric* has a recorded value.
        """
        return get_available_years_for_metric(metric)

    @_make_tool
    def filter_years_between_tool(years: List[int], start_year: int, end_year: int) -> List[int]:
        """Keep only the years that fall inside ``[start_year, end_year]``.

        Args:
            years (List[int]): Candidate years.
            start_year (int): First year (inclusive).
            end_year (int): Last year (inclusive).

        Returns:
            List[int]: The subset of *years* inside the requested range.
        """
        return filter_years_between(years, start_year, end_year)

    @_make_tool
    def get_metric_amount_tool(metric: str, year: int) -> float:
        """Fetch the numeric value (in **millions of USD**) for *metric* @ *year*.

        Args:
            metric (str): Name of the metric (e.g. ``"cash_flow"``).
            year (int): Fiscal year (e.g. ``2012``).

        Returns:
            float: Amount expressed in millions of dollars.
        """
        return get_metric_amount(metric, year)

    @_make_tool
    def compute_arithmetic_mean_tool(numbers: List[float]) -> float:
        """Compute the arithmetic mean of *numbers*.

        Args:
            numbers (List[float]): A **non-empty** list of numeric values.

        Returns:
            float: The average of the supplied values.
        """
        return compute_arithmetic_mean(numbers)

    # ---------------------------------------------------------------------
    # Distraction / supplementary tools – not needed for the optimal plan
    # ---------------------------------------------------------------------
    @_make_tool
    def get_macro_indicator_value_tool(indicator: str, year: int) -> float:
        """Return a macro-economic indicator value (irrelevant to the task).

        Args:
            indicator (str): Name of the macro indicator, e.g. ``"GDP_Growth"``.
            year (int): Calendar year.

        Returns:
            float: The indicator’s value.
        """
        return get_macro_indicator_value(indicator, year)

    @_make_tool
    def get_project_capex_tool(project_name: str, year: int) -> float:
        """Return capital expenditure for *project_name* in *year* (decoy tool).

        Args:
            project_name (str): Internal project name.
            year (int): Fiscal year.

        Returns:
            float: CAPEX in millions of USD.
        """
        return get_project_capex(project_name, year)

###############################################################################
# Deterministic fallback – executed when *smolagents* is unavailable.
###############################################################################

def _deterministic_answer() -> str:
    """Replicate the logic from *correct_plan_augmented.py* without an LLM."""

    target_metric = "cash_flow"

    # 1. Confirm metric exists
    if target_metric not in list_all_metrics():
        raise RuntimeError("Required metric 'cash_flow' not found in DB.")

    # 2. Fetch years 2011-2013
    years = get_available_years_for_metric(target_metric)
    years = filter_years_between(years, 2011, 2013)
    if set(years) != {2011, 2012, 2013}:
        raise RuntimeError("Database lacks complete data for 2011–2013 cash-flow.")

    # 3. Retrieve values and compute mean
    values = [get_metric_amount(target_metric, y) for y in sorted(years)]
    avg_value = compute_arithmetic_mean(values)
    return str(int(round(avg_value)))

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM-powered agent (if possible) or use deterministic fallback."""

    parser = argparse.ArgumentParser(description="Financial QA agent – average cash-flow use-case")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning / tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (smolagents)")
    parser.add_argument("--api_key", default=None, help="LLM provider API key (optional)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # If smolagents is not present, fall back to deterministic logic.
    # ------------------------------------------------------------------
    if not _SMOLAGENTS_AVAILABLE:
        answer = _deterministic_answer()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"answer": answer, "strategy": "deterministic"}))
        return

    # ------------------------------------------------------------------
    # smolagents is available – build the agent and execute.
    # ------------------------------------------------------------------
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    tool_objects = [
        list_all_metrics_tool,
        get_available_years_for_metric_tool,
        filter_years_between_tool,
        get_metric_amount_tool,
        compute_arithmetic_mean_tool,
        get_macro_indicator_value_tool,  # noise
        get_project_capex_tool,          # noise
    ]

    model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=2,
        return_full_result=True,
    )

    # Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # Run the agent
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps(
            {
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
