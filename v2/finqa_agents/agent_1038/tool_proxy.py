from __future__ import annotations

"""tool_proxy.py
Bridge module that adapts the low-level helper functions defined in
*tools_augmented.py* so that they can be consumed by HuggingFace’s
*smolagents* runtime.  Each helper is wrapped with the `@_make_tool`
decorator which attaches a JSON schema allowing the LLM to discover the
function signature and call it autonomously.

The list `TOOLS` is what `agent_runner.py` imports and feeds into the
`ToolCallingAgent` builder.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw helper functions exposed by the synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names,
    get_plan_id_by_name,
    get_plan_metadata,
    list_years_with_expected_returns,
    get_expected_return_millions,
    get_actual_return_millions,
    get_fx_rate,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# JSON-schema-enabled wrappers (these are the actual callable “tools”)
# ---------------------------------------------------------------------------


@_make_tool
def list_all_plan_names_tool() -> List[str]:
    """Return human-readable names of every benefit plan in the database."""

    return list_all_plan_names()


@_make_tool
def get_plan_id_by_name_tool(plan_name: str) -> Optional[int]:
    """Translate a `plan_name` string to its numeric identifier.

    Args:
        plan_name: Exact plan name as obtained from
            `list_all_plan_names_tool()`.
    Returns:
        Corresponding `plan_id` integer, or `None` if not found.
    """

    return get_plan_id_by_name(plan_name)


@_make_tool
def get_plan_metadata_tool(plan_id: int) -> Optional[Dict[str, Any]]:
    """Fetch basic metadata (region, type, currency) for a given plan.

    Args:
        plan_id: Numeric identifier of the plan.
    Returns:
        Dictionary with keys `plan_name`, `region`, `plan_type`, `currency`,
        or `None` if the id is unknown.
    """

    return get_plan_metadata(plan_id)


@_make_tool
def list_years_with_expected_returns_tool(plan_id: int) -> List[int]:
    """List years for which an *expected* return exists for the plan.

    Args:
        plan_id: Numeric identifier of the plan.
    Returns:
        Chronologically ordered list of years.
    """

    return list_years_with_expected_returns(plan_id)


@_make_tool
def get_expected_return_millions_tool(plan_id: int, year: int) -> Optional[float]:
    """Return expected return (in millions) for `plan_id` / `year`.

    Args:
        plan_id: Numeric identifier.
        year: Calendar year.
    Returns:
        Expected return in millions, or `None` if missing.
    """

    return get_expected_return_millions(plan_id, year)


@_make_tool
def get_actual_return_millions_tool(plan_id: int, year: int) -> Optional[float]:
    """Return *actual* return (in millions) – usually a distraction.

    Args:
        plan_id: Numeric identifier.
        year: Calendar year.
    Returns:
        Actual return in millions, or `None` if unavailable.
    """

    return get_actual_return_millions(plan_id, year)


@_make_tool
def get_fx_rate_tool(year: int, currency: str) -> Optional[float]:
    """Fetch the USD exchange rate for `currency` in `year`.

    Args:
        year: Calendar year.
        currency: ISO 4217 code.
    Returns:
        FX rate (1 USD = ? units of `currency`) or `None` if absent.
    """

    return get_fx_rate(year, currency)


@_make_tool
def calculate_percentage_change_tool(old: float, new: float) -> float:
    """Compute percentage change from `old` to `new` (positive ⇒ increase).

    Args:
        old: Original numeric value.
        new: New numeric value.
    Returns:
        Percentage change expressed as a float.
    """

    return calculate_percentage_change(old, new)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_plan_names_tool,
    get_plan_id_by_name_tool,
    get_plan_metadata_tool,
    list_years_with_expected_returns_tool,
    get_expected_return_millions_tool,
    get_actual_return_millions_tool,
    get_fx_rate_tool,
    calculate_percentage_change_tool,
]
