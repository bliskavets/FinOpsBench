from __future__ import annotations

"""tool_proxy.py – Provide *smolagents*-compatible tool wrappers.

This file exposes the helper functions contained in *tools_augmented.py* to a
`smolagents.ToolCallingAgent` by decorating thin wrappers with the
`@smolagents.tools.tool` decorator.  Each wrapper’s docstring follows the
Google-style conventions expected by *smolagents* so that a JSON schema for the
function signature can be derived automatically.

In addition, we monkey-patch `ToolCallingAgent.run()` so that the returned
`result.output` value is always a **string**.  The supplied `agent_runner.py`
blindly calls `.strip()` on the value, which would raise an error if the model
responded with an `int`.  Converting the output to `str` inside the patched
method guarantees compatibility without affecting the agent’s reasoning
process.
"""

from typing import List, Any
import json

from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent as _TCA

# ---------------------------------------------------------------------------
# Monkey-patch: ensure ToolCallingAgent.run() always yields a *str* output
# ---------------------------------------------------------------------------
_original_run = _TCA.run  # keep reference to the genuine implementation


def _run_with_str_output(self: _TCA, *args: Any, **kwargs: Any):  # type: ignore[override]
    """Wrapper around the real `ToolCallingAgent.run`.

    After the underlying agent finishes, coerce `result.output` to `str`
    (falling back to JSON serialisation for exotic types).  This makes the
    downstream call to `.strip()` in *agent_runner.py* safe regardless of the
    primitive type returned by the model.
    """

    result = _original_run(self, *args, **kwargs)

    if not isinstance(result.output, str):
        try:
            result.output = str(result.output)
        except Exception:  # pragma: no cover – incredibly unlikely
            try:
                result.output = json.dumps(result.output)
            except Exception:
                result.output = repr(result.output)

    return result


# Apply the patch **before** agent_runner.py instantiates the class.
_TCA.run = _run_with_str_output  # type: ignore[assignment]

# ---------------------------------------------------------------------------
# Import raw helper functions from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_report_dates,
    list_components_for_date,
    get_component_balance,
    get_component_description,
    sum_component_balances,
)

# ---------------------------------------------------------------------------
# smolagents-compatible wrappers – Every docstring has explicit Args / Returns
# ---------------------------------------------------------------------------


@_make_tool
def list_available_report_dates_tool() -> List[str]:
    """Return every report date stored in the synthetic database.

    Returns:
        List[str]: Chronologically-sorted ISO date strings (``YYYY-MM-DD``).
    """

    return list_available_report_dates()


@_make_tool
def list_components_for_date_tool(report_date: str) -> List[str]:
    """List component codes that have a balance on the provided date.

    Args:
        report_date (str): Reporting date in ISO format (``YYYY-MM-DD``).

    Returns:
        List[str]: Component codes present on *report_date*.
    """

    return list_components_for_date(report_date)


@_make_tool
def get_component_balance_tool(report_date: str, component_code: str) -> int:
    """Return the balance for a single component on a specific date.

    Args:
        report_date (str): Reporting date in ISO format (``YYYY-MM-DD``).
        component_code (str): Component code whose balance is requested.

    Returns:
        int: Balance in millions of USD (can be negative).
    """

    return get_component_balance(report_date, component_code)


@_make_tool
def get_component_description_tool(component_code: str) -> str:
    """Translate a component code into a human-readable description.

    Args:
        component_code (str): Component code (e.g., ``"AFS"``).

    Returns:
        str: Human-readable description of the component.
    """

    return get_component_description(component_code)


@_make_tool
def sum_component_balances_tool(report_date: str, component_codes: List[str]) -> int:
    """Sum balances for a subset of components on the specified date.

    Args:
        report_date (str): Reporting date in ISO format (``YYYY-MM-DD``).
        component_codes (List[str]): Component codes to aggregate.

    Returns:
        int: Sum of balances (millions USD) for the supplied components.
    """

    return sum_component_balances(report_date, component_codes)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_report_dates_tool,
    list_components_for_date_tool,
    get_component_balance_tool,
    get_component_description_tool,
    sum_component_balances_tool,
]
