import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Optional import of *smolagents*.  In test environments without the package
# we silently fall back to a deterministic "dummy" execution path so that the
# whole repo keeps working offline.
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents import ToolCallingAgent   # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – package might be missing in CI
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific functions that actually talk to the (augmented) SQLite DB.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metric_codes,
    get_metric_id,
    get_raw_metric_value,
    get_unit_code_for_metric_value,
    convert_unit,
    calculate_percent_change,
    get_metric_value_in_millions,
)

# ---------------------------------------------------------------------------
# smolagents requires that every *tool* has a doc-string that explicitly
# documents each argument.  Otherwise its automatic JSON-schema generation
# fails (see the stack-trace in the previous attempt).  The wrappers below do
# nothing but forward the call to the real implementation, yet they contain
# fully-fledged Google-style doc-strings so that schema creation succeeds.
# ---------------------------------------------------------------------------
if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_metric_codes_tool() -> List[str]:
        """Return all metric codes registered in the system.

        Returns:
            List[str]: A lexicographically sorted list of metric codes, e.g.
            `["average_dear", "end_of_period_dear", ...]`.
        """
        return list_metric_codes()

    @_make_tool
    def get_metric_id_tool(metric_code: str) -> int:
        """Translate a *metric_code* into its numeric identifier.

        Args:
            metric_code (str): Human-readable metric code, for example
                "average_dear".

        Returns:
            int: Internal numeric identifier that uniquely represents the
            metric inside the database.
        """
        return get_metric_id(metric_code)

    @_make_tool
    def get_raw_metric_value_tool(metric_id: int, fiscal_year: int) -> float:
        """Retrieve the *raw* stored amount for a metric and fiscal year.

        Args:
            metric_id (int): Numeric identifier of the metric (see
                `get_metric_id_tool`).
            fiscal_year (int): Year of interest, e.g. `2002`.

        Returns:
            float: Raw numeric value as stored in the database (unit depends on
            the associated `unit_id`).
        """
        return get_raw_metric_value(metric_id, fiscal_year)

    @_make_tool
    def get_unit_code_for_metric_value_tool(metric_id: int, fiscal_year: int) -> str:
        """Return the unit code for a given metric/year value.

        Args:
            metric_id (int): Numeric identifier of the metric.
            fiscal_year (int): Fiscal year, e.g. `2001`.

        Returns:
            str: Unit code such as ``"USD"`` or ``"USD_MILLIONS"``.
        """
        return get_unit_code_for_metric_value(metric_id, fiscal_year)

    @_make_tool
    def convert_unit_tool(value: float, from_unit_code: str, to_unit_code: str) -> float:
        """Convert a numeric amount from one unit into another.

        Args:
            value (float): The numeric value to convert.
            from_unit_code (str): Unit code of *value* (e.g. ``"USD"``).
            to_unit_code (str): Desired target unit code (e.g. ``"USD_MILLIONS"``).

        Returns:
            float: *value* expressed in the target unit.
        """
        return convert_unit(value, from_unit_code, to_unit_code)

    @_make_tool
    def calculate_percent_change_tool(old_value: float, new_value: float, precision: int = 1) -> float:
        """Compute percentage change from *old_value* to *new_value*.

        Args:
            old_value (float): Reference value.
            new_value (float): New value to compare against *old_value*.
            precision (int, optional): Number of decimal places to round the
                result to. Defaults to ``1``.

        Returns:
            float: Percentage change rounded to *precision* decimal places.
        """
        return calculate_percent_change(old_value, new_value, precision)

    @_make_tool
    def get_metric_value_in_millions_tool(metric_code: str, fiscal_year: int) -> float:
        """Convenience helper that returns a metric value in USD *millions*.

        Args:
            metric_code (str): Metric code, e.g. ``"average_dear"``.
            fiscal_year (int): Year for which the metric is requested.

        Returns:
            float: Metric value converted to millions of USD.
        """
        return get_metric_value_in_millions(metric_code, fiscal_year)

# ---------------------------------------------------------------------------
# A deterministic fall-back plan for environments without LLM connectivity.
# ---------------------------------------------------------------------------

def _run_dummy_plan() -> str:
    """Compute the answer via direct function calls – used when no LLM.

    Returns:
        str: The final answer string with a percent sign, e.g. ``"68.8%"``.
    """
    metric_id = get_metric_id("average_dear")

    values_mn = {}
    for yr in (2001, 2002):
        raw_val = get_raw_metric_value(metric_id, yr)
        unit_code = get_unit_code_for_metric_value(metric_id, yr)
        values_mn[yr] = convert_unit(raw_val, unit_code, "USD_MILLIONS")

    pct = calculate_percent_change(values_mn[2001], values_mn[2002], precision=1)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Helper to build a real *smolagents* ToolCallingAgent when requested.
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Initialise and return a ToolCallingAgent wired to our tool wrappers."""
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents package is not installed; cannot use LLM mode.")

    tool_objs = [
        list_metric_codes_tool,
        get_metric_id_tool,
        get_raw_metric_value_tool,
        get_unit_code_for_metric_value_tool,
        convert_unit_tool,
        calculate_percent_change_tool,
        get_metric_value_in_millions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Execute the agent (dummy or LLM) and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the DE@R financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose agent output")
    parser.add_argument("--model_name", default="dummy", help="LLM name; use 'dummy' for offline deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM provider (if needed)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt (kept for parity but unused in dummy mode)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Choose execution path
    if args.model_name.lower() == "dummy":
        final_answer = _run_dummy_plan().strip()
        verbose_payload: Dict[str, Any] = {
            "mode": "dummy",
            "answer": final_answer,
            "steps": [
                "lookup metric_id for 'average_dear'",
                "retrieve raw values for 2001 & 2002",
                "convert each to USD millions",
                "calculate percent change (precision=1)",
            ],
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)  # type: ignore – smolagents runtime API
        final_answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "full_result": result.model_dump() if hasattr(result, "model_dump") else str(result),
        }

    # 3️⃣  Persist both the concise answer and the verbose trace
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
