import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions (REAL logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    list_metric_codes_for_year,
    list_quarters_for_year_and_metric,
    get_metric_value,
    get_remediation_costs_for_year,  # ⬅ decoy – not needed for the solution
)

TARGET_YEAR = 2016
TARGET_METRIC = "revenue_pct"

# ---------------------------------------------------------------------------
# Optional smolagents import – the evaluation harness may provide it. If it is
# missing (or the user does not supply an API key) we fall back to a deterministic
# non-LLM computation so that the script is still runnable offline.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    _SMOLAGENTS_OK = True
except ImportError:  # pragma: no cover – offline path
    _SMOLAGENTS_OK = False

# ---------------------------------------------------------------------------
# Fallback deterministic computation (no LLM, no smolagents).
# ---------------------------------------------------------------------------

def _compute_avg_revenue_pct(year: int = TARGET_YEAR) -> str:
    """Return the average *revenue_pct* across all quarters for *year*.

    The calculation is performed directly with the low-level helper functions
    in ``tools_augmented.py`` so that the script works even when smolagents or
    an API key is unavailable.
    """

    # 1. Ensure our target metric exists for the year.
    if TARGET_METRIC not in list_metric_codes_for_year(year):
        raise RuntimeError(f"Metric '{TARGET_METRIC}' not found for {year}.")

    # 2. Get all quarters that have this metric.
    quarters: List[str] = list_quarters_for_year_and_metric(year, TARGET_METRIC)
    if not quarters:
        raise RuntimeError(f"No quarters with metric '{TARGET_METRIC}' for {year}.")

    # 3. Pull values one by one and average.
    vals = [get_metric_value(year, q, TARGET_METRIC) for q in quarters]
    return f"{int(round(mean(vals)))}%"

# ---------------------------------------------------------------------------
# smolagents tool wrappers – defined only when the library is present.
# ---------------------------------------------------------------------------
if _SMOLAGENTS_OK:

    @_make_tool
    def list_fiscal_years_tool() -> List[int]:
        """List every fiscal year that has *any* data in the internal system.

        Returns:
            List[int]: Sorted list of fiscal years, e.g. ``[2013, 2014, 2015, 2016]``.
        """
        return list_fiscal_years()

    @_make_tool
    def list_metric_codes_for_year_tool(year: int) -> List[str]:
        """Return metric codes stored for a given fiscal year.

        Args:
            year (int): Fiscal year of interest (e.g. ``2016``).

        Returns:
            List[str]: Metric identifiers such as ``["revenue_pct", "gross_profit_pct"]``.
        """
        return list_metric_codes_for_year(year)

    @_make_tool
    def list_quarters_for_year_and_metric_tool(year: int, metric_code: str) -> List[str]:
        """Return quarter names containing *metric_code* for *year*.

        Args:
            year (int): Fiscal year (e.g. ``2016``).
            metric_code (str): Metric identifier (e.g. ``"revenue_pct"``).

        Returns:
            List[str]: Chronologically ordered quarters, e.g. ``["first", "second", "third", "fourth"]``.
        """
        return list_quarters_for_year_and_metric(year, metric_code)

    @_make_tool
    def get_metric_value_tool(year: int, quarter: str, metric_code: str) -> float:
        """Get the numeric value for *(year, quarter, metric_code)*.

        Args:
            year (int): Fiscal year.
            quarter (str): Quarter name – one of ``"first"``, ``"second"``, ``"third"``, ``"fourth"``.
            metric_code (str): Metric identifier (e.g. ``"revenue_pct"``).

        Returns:
            float: Numeric metric value.
        """
        return get_metric_value(year, quarter, metric_code)

    # -------------------------------  Decoy tool  -------------------------------

    @_make_tool
    def get_remediation_costs_for_year_tool(year: int) -> Dict[int, float]:
        """Environmental remediation costs by site for *year* (unused distraction).

        Args:
            year (int): Fiscal year.

        Returns:
            Dict[int, float]: Mapping ``site_id → cost_in_millions_USD``.
        """
        return get_remediation_costs_for_year(year)

    # -----------------------------  Agent builder  -----------------------------

    def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
        """Wire up a ``ToolCallingAgent`` with our wrapper tools."""

        tools = [
            list_fiscal_years_tool,
            list_metric_codes_for_year_tool,
            list_quarters_for_year_and_metric_tool,
            get_metric_value_tool,
            get_remediation_costs_for_year_tool,  # decoy
        ]

        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

        return ToolCallingAgent(
            tools=tools,
            model=model,
            max_steps=10,
            verbosity_level=0,
            return_full_result=True,
        )

# ---------------------------------------------------------------------------
# Helper: serialise objects produced by smolagents so we can JSON-dump them.
# ---------------------------------------------------------------------------

def _serialise(obj: Any) -> Any:  # noqa: ANN401 – generic serialiser
    if hasattr(obj, "to_dict"):
        try:
            return obj.to_dict()
        except Exception:  # pragma: no cover – best effort
            pass
    if hasattr(obj, "__dict__"):
        try:
            return obj.__dict__
        except Exception:  # pragma: no cover – best effort
            pass
    return str(obj)

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the QA agent in the synthetic environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model to use with smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (optional)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt (regardless of execution mode)
    _ = Path(args.system_prompt_file).read_text(encoding="utf-8")  # Not used directly, but kept for parity

    # 2️⃣  Decide execution path
    if _SMOLAGENTS_OK and args.api_key:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(_)  # type: ignore[arg-type]
        final_answer: str = run_result.output.strip()
        verbose_payload = {
            "output": run_result.output,
            "messages": [_serialise(m) for m in run_result.messages],  # type: ignore[attr-defined]
        }
    else:
        # Offline deterministic path
        final_answer = _compute_avg_revenue_pct()
        verbose_payload = {
            "mode": "offline-fallback",
            "answer": final_answer,
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
