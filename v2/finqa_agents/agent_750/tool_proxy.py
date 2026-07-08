from __future__ import annotations

"""tool_proxy.py
This module exposes the exact same toolbox that exists in *tools_augmented.py*
but re-packaged for the *smolagents* framework so that *agent_runner.py* can
import it directly.

Each function below is wrapped with the `@tool` decorator provided by
`smolagents.tools`.  The original business logic lives in *tools_augmented.py* —
we merely forward the calls.
"""

from typing import Any, Dict, List, Tuple

from tools_augmented import (
    search_plans,
    list_period_labels,
    get_payment_period_amount,
    get_yearly_payment,
    sum_yearly_payments,
    get_random_employee_profile,
    list_employee_contributions,
)

# ---------------------------------------------------------------------------
# smolagents tool decorator --------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the evaluation environment should provide it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# MAIN set of tools (needed for the optimal reasoning path)
# ---------------------------------------------------------------------------

@_make_tool
def search_plans_tool(keyword: str) -> List[Tuple[int, str]]:
    """Search benefit / retirement plans whose name contains *keyword*.

    Args:
        keyword: Sub-string that must appear in the plan name (case-insensitive).

    Returns:
        A list of tuples ``(plan_id, plan_name)`` ordered by ``plan_id``.
    """

    return search_plans(keyword)


@_make_tool
def list_period_labels_tool(plan_id: int) -> List[str]:
    """Return all period labels for a specific plan.

    Args:
        plan_id: Identifier of the plan as returned by ``search_plans_tool``.

    Returns:
        List of period labels (e.g. ``"2015"``, ``"2016-2020"``) ordered
        chronologically.
    """

    return list_period_labels(plan_id)


@_make_tool
def get_payment_period_amount_tool(plan_id: int, label: str) -> float:
    """Fetch the anticipated payment (in millions) for a given period label.

    Args:
        plan_id: Identifier of the plan.
        label: Period label such as ``"2015"`` or ``"2016-2020"``.

    Returns:
        Anticipated benefit payment expressed in *millions* of USD.
    """

    return get_payment_period_amount(plan_id, label)


# ---------------------------------------------------------------------------
# Alternative, finer-grained tools (not strictly required but available)
# ---------------------------------------------------------------------------

@_make_tool
def get_yearly_payment_tool(plan_id: int, year: int) -> float:
    """Retrieve the anticipated payment for a single calendar *year*.

    Args:
        plan_id: Identifier of the plan.
        year: Calendar year (e.g. ``2017``).

    Returns:
        Anticipated benefit payment for that year (*millions* of USD).
    """

    return get_yearly_payment(plan_id, year)


@_make_tool
def sum_yearly_payments_tool(plan_id: int, start_year: int, end_year: int) -> float:
    """Sum yearly payments over an inclusive range of years.

    Args:
        plan_id: Identifier of the plan.
        start_year: First year in the range.
        end_year: Last year in the range (inclusive).

    Returns:
        Total anticipated benefit payments (*millions* of USD*) for the range.
    """

    return sum_yearly_payments(plan_id, start_year, end_year)


# ---------------------------------------------------------------------------
# Distractor / noise tools (they do **not** help answer the main question)
# ---------------------------------------------------------------------------

@_make_tool
def get_random_employee_profile_tool() -> Dict[str, Any]:
    """Return a random employee profile (mostly for distraction).

    Args:
        None

    Returns:
        A dictionary describing a random employee (id, name, department, etc.).
    """

    return get_random_employee_profile()


@_make_tool
def list_employee_contributions_tool(employee_id: int) -> List[Tuple[int, int, float]]:
    """List all contribution records for a specific employee.

    Args:
        employee_id: Unique identifier of the employee.

    Returns:
        A list of tuples ``(year, plan_id, contribution_millions)`` ordered by
        year.
    """

    return list_employee_contributions(employee_id)


# ---------------------------------------------------------------------------
# TOOLS catalog – this is what *agent_runner.py* expects to import
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools (optimal path)
    search_plans_tool,
    list_period_labels_tool,
    get_payment_period_amount_tool,
    # Alternative granular tools
    get_yearly_payment_tool,
    sum_yearly_payments_tool,
    # Noise / distraction tools
    get_random_employee_profile_tool,
    list_employee_contributions_tool,
]

__all__ = ["TOOLS"]