import argparse
import json
import sys
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Optional dependency – the `smolagents` package will be present in the
# evaluation environment.  We still allow the script to work in an *offline*
# mode when the package is missing so that unit-tests do not fail.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – injected at eval time

    # Create *very* small shims so the script can still run offline.
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

    def _make_tool(fn):  # type: ignore
        """Fallback decorator that returns the function unchanged."""
        return fn

# ---------------------------------------------------------------------------
# Domain-specific primitives imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_vehicle_count_by_business_line,
    get_fuel_mix_percentage,
    list_all_business_lines,
    get_average_vehicle_age,
    get_corporate_kpi,
    list_all_kpis,
    get_facility_next_audit_date,
)

# ---------------------------------------------------------------------------
# smolagents – wrap each function so the LLM can call it.
# The docstrings follow the Args / Returns convention that smolagents parses.
# ---------------------------------------------------------------------------


@_make_tool
def get_vehicle_count_by_business_line_tool(line_name: str) -> int:
    """Return the *vehicle count* for the specified business line.

    Args:
        line_name: Name of the business line (case-insensitive) – e.g. "residential".

    Returns:
        Number of vehicles in the requested business line.
    """
    return get_vehicle_count_by_business_line(line_name)


@_make_tool
def get_fuel_mix_percentage_tool(fuel_name: str) -> float:
    """Return the **percentage share** of a given fuel in the overall fleet.

    Args:
        fuel_name: Fuel type such as "cng", "diesel" or "electric".

    Returns:
        Percentage (0-100) of vehicles that operate on this fuel.
    """
    return get_fuel_mix_percentage(fuel_name)


# -------------- supplementary (not strictly required) tools --------------


@_make_tool
def list_all_business_lines_tool() -> List[str]:
    """List all business line names currently in the database.

    Returns:
        Alphabetically sorted list of business-line names.
    """
    return list_all_business_lines()


@_make_tool
def get_average_vehicle_age_tool(line_name: str) -> float:
    """Return the **average vehicle age** for the specified business line.

    Args:
        line_name: Business-line name – case-insensitive.

    Returns:
        Average vehicle age expressed in years (float).
    """
    return get_average_vehicle_age(line_name)


@_make_tool
def get_corporate_kpi_tool(kpi_name: str) -> float:
    """Return the value of a corporate KPI stored in the database.

    Args:
        kpi_name: Identifier such as "fleet_total_vehicle_count".

    Returns:
        KPI value as float.
    """
    return get_corporate_kpi(kpi_name)


@_make_tool
def list_all_kpis_tool() -> List[Tuple[str, float]]:
    """Return all KPI name/value pairs – mostly a distraction.

    Returns:
        List of (kpi_name, kpi_value) tuples.
    """
    return list_all_kpis()


# ----------------------------- red-herring tool -----------------------------


@_make_tool
def get_facility_next_audit_date_tool(facility_id: int) -> str:
    """Return the next audit date for a maintenance facility (irrelevant).

    Args:
        facility_id: Numeric facility identifier.

    Returns:
        Next audit date in ISO format (YYYY-MM-DD).
    """
    return get_facility_next_audit_date(facility_id)


TOOLS = [
    get_vehicle_count_by_business_line_tool,
    get_fuel_mix_percentage_tool,
    list_all_business_lines_tool,
    get_average_vehicle_age_tool,
    get_corporate_kpi_tool,
    list_all_kpis_tool,
    get_facility_next_audit_date_tool,
]

# ---------------------------------------------------------------------------
# Helper – deterministic offline computation (no LLM, no external calls)
# ---------------------------------------------------------------------------

def _offline_answer() -> str:
    """Return the correct answer using direct function calls (for tests)."""
    total = get_corporate_kpi("fleet_total_vehicle_count")
    pct = get_fuel_mix_percentage("cng")
    return str(int(round(total * (pct / 100.0))))


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple imperative entry-point
    """Run the agent (online via LLM or offline) and persist its output."""

    parser = argparse.ArgumentParser(description="Run Fleet-CNG tool-calling agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose reasoning / trace")
    parser.add_argument("--model_name", default="offline", help="LLM model identifier or 'offline'")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM provider (if any)")
    args = parser.parse_args()

    # ------------------------------ OFFLINE MODE ------------------------------
    if args.model_name.lower() == "offline":
        answer = _offline_answer()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "offline", "answer": answer}))
        return

    # ------------------------------- ONLINE MODE ------------------------------
    if ToolCallingAgent is None or OpenAIModel is None:
        sys.stderr.write("smolagents package not available – cannot run in online mode.\n")
        sys.exit(1)

    system_prompt = Path(args.system_prompt_file).read_text()

    model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

    result = agent.run(system_prompt)

    # `agent.run` may return a plain string or an object (e.g., RunResult).
    if isinstance(result, str):
        final_answer = result.strip()
        trace_dict = {"output": final_answer}
    else:
        # Newer versions of smolagents return a RunResult dataclass.
        try:
            trace_dict = result.to_dict()  # type: ignore[attr-defined]
        except AttributeError:
            # Fallback: use the dataclass __dict__ representation.
            trace_dict = vars(result)
        final_answer = (trace_dict.get("output") or "").strip()

    # ------------------------------ PERSIST ------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(trace_dict, default=str))


if __name__ == "__main__":
    main()
