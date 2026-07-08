from __future__ import annotations

"""tool_proxy.py

Expose the helper functions defined in `tools_augmented.py` as *smolagents*
compatible tools.  Each helper is wrapped with the `@tool` decorator coming
from `smolagents.tools`; the decorated callables are gathered in the `TOOLS`
list that `agent_runner.py` imports.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_plans,
    get_plan_id_by_name,
    get_issuance_event_ids,
    get_shares_issued,
    get_weighted_avg_price,
    get_closing_price,
    estimate_cash_for_issuance_using_weighted_price,
    convert_to_millions,
    get_yearly_summary_cash,
)

################################################################################
# 🛠  One thin wrapper per low-level helper – *all* arguments documented!       #
################################################################################


@_make_tool
def list_all_plans_tool() -> List[str]:
    """Return the names of every share-related plan stored in the database.

    Args:
    Returns:
        A list with the human-readable names of all plans (sorted).
    """

    return list_all_plans()


@_make_tool
def get_plan_id_by_name_tool(plan_name: str) -> int:
    """Translate a human-readable plan name into its internal numeric id.

    Args:
        plan_name: Exact (case-insensitive) name of the plan whose identifier
            is required.
    Returns:
        The integer `plan_id` that uniquely identifies the requested plan.
    """

    return get_plan_id_by_name(plan_name)


@_make_tool
def get_issuance_event_ids_tool(year: int, plan_id: int) -> List[int]:
    """Return identifiers of issuance events belonging to a plan in a year.

    Args:
        year: Calendar year of interest (e.g. **2016**).
        plan_id: Numeric identifier of the plan (as returned by
            `get_plan_id_by_name`).
    Returns:
        A list with `issuance_id` values ordered by event date.
    """

    return get_issuance_event_ids(year, plan_id)


@_make_tool
def get_shares_issued_tool(issuance_id: int) -> int:
    """Return how many shares were issued in the specified issuance event.

    Args:
        issuance_id: Identifier of the issuance event.
    Returns:
        Number of shares issued (`int`).
    """

    return get_shares_issued(issuance_id)


@_make_tool
def get_weighted_avg_price_tool(issuance_id: int) -> Optional[float]:
    """Return the weighted-average issue price (USD/share) recorded for an event.

    Args:
        issuance_id: Identifier of the issuance event.
    Returns:
        The weighted-average price in USD per share, or **None** when the
        value is not recorded in the database.
    """

    return get_weighted_avg_price(issuance_id)


@_make_tool
def get_closing_price_tool(issuance_id: int) -> Optional[float]:
    """Return the closing market price (USD/share) stored for the event.

    Args:
        issuance_id: Identifier of the issuance event.
    Returns:
        Closing price in USD per share, or **None** if not available.
    """

    return get_closing_price(issuance_id)


@_make_tool
def estimate_cash_for_issuance_using_weighted_price_tool(issuance_id: int) -> float:
    """Return *shares × weighted-average price* (USD) for an issuance event.

    Args:
        issuance_id: Identifier of the issuance event.
    Returns:
        Cash raised for the event expressed in **USD**.
    Raises:
        ValueError: When the event lacks a weighted-average price.
    """

    return estimate_cash_for_issuance_using_weighted_price(issuance_id)


@_make_tool
def convert_to_millions_tool(amount_dollars: float) -> float:
    """Convert a dollar amount to millions (rounded to one decimal place).

    Args:
        amount_dollars: The amount in plain USD that should be converted.
    Returns:
        The same amount expressed in millions of USD (e.g. 4_500_000 → 4.5).
    """

    return convert_to_millions(amount_dollars)


@_make_tool
def get_yearly_summary_cash_tool(year: int, plan_name: str) -> Optional[float]:
    """Return the pre-calculated cash figure (millions) from the *yearly_summary* table.

    Args:
        year: Calendar year of interest.
        plan_name: Human-readable name of the plan.
    Returns:
        Cash figure in millions (**float**) when available; otherwise **None**.
    """

    return get_yearly_summary_cash(year, plan_name)

################################################################################
# 📦  Aggregate all wrapped tools – order doesn’t matter for smolagents        #
################################################################################

TOOLS = [
    list_all_plans_tool,
    get_plan_id_by_name_tool,
    get_issuance_event_ids_tool,
    get_shares_issued_tool,
    get_weighted_avg_price_tool,
    get_closing_price_tool,
    estimate_cash_for_issuance_using_weighted_price_tool,
    convert_to_millions_tool,
    get_yearly_summary_cash_tool,
]
