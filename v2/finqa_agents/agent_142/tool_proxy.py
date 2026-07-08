from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *domain* functions contained in ``tools_augmented.py`` as
smolagents-compatible tools so that they can be consumed by
``agent_runner.py``.

Every public function in *tools_augmented* is wrapped with the
``@tool`` decorator (re-exported here as ``_make_tool``).  The wrappers add
rich Google-style doc-strings so that *smolagents* can automatically derive
JSON-schemas for function arguments / return types.
"""

from typing import List

# ---------------------------------------------------------------------------
# External business-logic functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plans,
    find_plan_id,
    list_periods_for_plan,
    get_period_id,
    get_payment_amount,
    calculate_ratio,
    usd_to_eur,
)

# ---------------------------------------------------------------------------
# smolagents decorator – provide graceful fallback if the library is absent
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – offline / unit-test safety

    def _make_tool(fn):  # type: ignore
        """Fallback that returns the original function unchanged."""

        return fn

# ---------------------------------------------------------------------------
#  Wrapped tool definitions
# ---------------------------------------------------------------------------


@_make_tool
def list_all_plans_tool() -> List[str]:
    """Return the names of **all** benefit plans stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of plan names.
    """

    return list_all_plans()


@_make_tool
def find_plan_id_tool(plan_name: str) -> int:
    """Translate a *plan name* into its internal numeric identifier.

    Args:
        plan_name (str): Exact plan name, e.g. "qualified defined benefit pension plans".

    Returns:
        int: Unique ID for the specified plan.
    """

    return find_plan_id(plan_name)


@_make_tool
def list_periods_for_plan_tool(plan_id: int) -> List[str]:
    """List the period labels for which a given plan has payment data.

    Args:
        plan_id (int): Numeric ID of the plan (see ``find_plan_id_tool``).

    Returns:
        List[str]: Sorted list of period labels such as "2019" or "2024-2028".
    """

    return list_periods_for_plan(plan_id)


@_make_tool
def get_period_id_tool(period_label: str) -> int:
    """Convert a human-readable period label into its numeric database ID.

    Args:
        period_label (str): For example "2019" or "2024-2028".

    Returns:
        int: Unique identifier of the period.
    """

    return get_period_id(period_label)


@_make_tool
def get_payment_amount_tool(plan_id: int, period_id: int) -> float:
    """Retrieve the benefit-payment amount for a *(plan, period)* tuple.

    Args:
        plan_id (int): ID of the plan.
        period_id (int): ID of the period.

    Returns:
        float: Payment amount in **millions** of USD.
    """

    return get_payment_amount(plan_id, period_id)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, round_to: int = 2) -> float:
    """Compute *numerator / denominator* and round the result.

    Args:
        numerator (float): Dividend.
        denominator (float): Divisor (must be non-zero).
        round_to (int, optional): Decimal precision. Defaults to 2.

    Returns:
        float: Rounded ratio.
    """

    return calculate_ratio(numerator, denominator, round_to)


@_make_tool
def usd_to_eur_tool(amount_usd: float, year: int) -> float:
    """Convert an amount from USD to EUR using the stored yearly FX rate.

    Args:
        amount_usd (float): Value in US dollars.
        year (int): Fiscal year determining the FX rate to use.

    Returns:
        float: Equivalent value in euros (rounded to two decimals).
    """

    return usd_to_eur(amount_usd, year)


# ---------------------------------------------------------------------------
#  Public list exported for *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_plans_tool,
    find_plan_id_tool,
    list_periods_for_plan_tool,
    get_period_id_tool,
    get_payment_amount_tool,
    calculate_ratio_tool,
    usd_to_eur_tool,
]
