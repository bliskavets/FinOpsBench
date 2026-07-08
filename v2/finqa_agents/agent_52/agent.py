import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_snapshot_dates,
    get_year_end_snapshot_date,
    get_snapshot_count,
    calculate_percentage_change,
    list_employees,
    get_employee_name,
    get_total_granted_for_employee,
    get_total_vested_for_employee,
)

# ---------------------------------------------------------------------------
# Attempt to import *smolagents*.  If unavailable we still allow an “offline”
# mode so that automated tests (that do not require an actual LLM backend)
# can run without failure.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover
    SMOLAGENTS_AVAILABLE = False

# Choose pass-through decorator when smolagents is missing
_tool_decorator = _make_tool if SMOLAGENTS_AVAILABLE else (lambda f: f)

# ---------------------------------------------------------------------------
#  Tool wrappers – every function MUST have a complete Google-style docstring
#  so that smolagents can auto-generate a JSON schema for tool calling.
# ---------------------------------------------------------------------------

@_tool_decorator
def list_snapshot_dates_tool() -> List[str]:
    """Return every date for which a company-wide non-vested-RSU snapshot exists.

    Returns:
        list[str]: ISO-formatted date strings (YYYY-MM-DD) ordered chronologically.
    """
    return list_snapshot_dates()


@_tool_decorator
def get_year_end_snapshot_date_tool(year: int) -> str:
    """Return the 31-December snapshot date for the specified *year*.

    Args:
        year (int): Calendar year, e.g. ``2012``.

    Returns:
        str: The exact date string in the form "YYYY-12-31".
    """
    return get_year_end_snapshot_date(year)


@_tool_decorator
def get_snapshot_count_tool(snapshot_date: str) -> int:
    """Return the number of non-vested RSUs outstanding on *snapshot_date*.

    Args:
        snapshot_date (str): ISO date string (YYYY-MM-DD).

    Returns:
        int: Count of non-vested RSUs (expressed in thousands).
    """
    return get_snapshot_count(snapshot_date)


@_tool_decorator
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change between *old_value* and *new_value*.

    Args:
        old_value (float): Starting value.
        new_value (float): New value.

    Returns:
        float: Percentage change (positive for increase, negative for decrease).
    """
    return calculate_percentage_change(old_value, new_value)

# ---------------------------------------------------------------------------
#  *Decoy* wrappers – not required for the optimal reasoning path but provided
#  to make the environment more challenging.
# ---------------------------------------------------------------------------

@_tool_decorator
def list_employees_tool() -> List[int]:
    """Return a list of all employee IDs present in the database.

    Returns:
        list[int]: Employee identifiers.
    """
    return list_employees()


@_tool_decorator
def get_employee_name_tool(employee_id: int) -> str:
    """Return the full name of the employee specified by *employee_id*.

    Args:
        employee_id (int): Unique employee identifier.

    Returns:
        str: Employee's full name.
    """
    return get_employee_name(employee_id)


@_tool_decorator
def get_total_granted_for_employee_tool(employee_id: int) -> int:
    """Return total RSUs ever granted to the employee (in thousands).

    Args:
        employee_id (int): Unique employee identifier.

    Returns:
        int: Quantity of RSUs granted (thousands).
    """
    return get_total_granted_for_employee(employee_id)


@_tool_decorator
def get_total_vested_for_employee_tool(employee_id: int) -> int:
    """Return total RSUs that have vested for the employee (in thousands).

    Args:
        employee_id (int): Unique employee identifier.

    Returns:
        int: Quantity of RSUs vested (thousands).
    """
    return get_total_vested_for_employee(employee_id)

# ---------------------------------------------------------------------------
# Helper: deterministic computation path used in “offline” execution mode
# ---------------------------------------------------------------------------

def _deterministic_answer() -> str:
    """Compute the required answer directly (no LLM)."""

    # Discovery step (mirrors intended agent behaviour)
    _ = list_snapshot_dates()

    # Obtain 31-Dec snapshots for both years
    dec2012 = get_year_end_snapshot_date(2012)
    dec2013 = get_year_end_snapshot_date(2013)

    # Fetch counts
    cnt2012 = get_snapshot_count(dec2012)
    cnt2013 = get_snapshot_count(dec2013)

    # Percentage change and formatting
    pct = calculate_percentage_change(cnt2012, cnt2013)
    pct_round = int(round(pct))
    return f"{pct_round}%" if pct_round < 0 else f"+{pct_round}%"

# ---------------------------------------------------------------------------
# Agent construction – only active when *smolagents* is available and the user
# wants to run with a real LLM.  In offline mode we bypass this entirely.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if not SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents package not installed – cannot build agent.")

    tool_objects: List[Tool] = [
        list_snapshot_dates_tool,
        get_year_end_snapshot_date_tool,
        get_snapshot_count_tool,
        calculate_percentage_change_tool,
        # decoys
        list_employees_tool,
        get_employee_name_tool,
        get_total_granted_for_employee_tool,
        get_total_vested_for_employee_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=2,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
#                            CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the RSU-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # -------------------------------------------------------------------
    # OFFLINE fast-path (used during automated tests)
    # -------------------------------------------------------------------
    if args.model_name.lower() == "offline":
        answer = _deterministic_answer()
        reasoning = {
            "mode": "offline",
            "answer": answer,
            "steps": [
                "Listed snapshot dates",
                "Identified 31-Dec snapshots for 2012 and 2013",
                "Fetched counts and computed percentage change",
            ],
        }
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps(reasoning, indent=2))
        return

    # -------------------------------------------------------------------
    # Normal path – rely on smolagents and a real LLM backend
    # -------------------------------------------------------------------
    if not SMOLAGENTS_AVAILABLE:
        raise RuntimeError(
            "smolagents not installed – cannot run agent with an LLM. "
            "Re-run with --model_name offline for deterministic execution."
        )

    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    Path(args.output).write_text(str(result.output).strip())

    verbose_payload = {
        "output": result.output,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
