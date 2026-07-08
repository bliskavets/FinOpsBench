from __future__ import annotations

"""tool_proxy.py

Adapter layer that converts the raw helper functions living in
``tools_augmented.py`` into *smolagents*-compatible tools.  Nothing here adds
new business logic – we merely wrap each helper with the ``@tool`` decorator
and provide fully-specified docstrings so that *smolagents* can derive an API
schema automatically.
"""

from typing import List, Tuple, Dict, Any, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helper imports (these contain the actual DB logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_schedule_id_by_description,
    get_payment_amount,
    get_summary_amount,
    list_all_schedule_descriptions,
    list_year_labels_for_schedule,
    get_all_payments_for_schedule,
    get_lease_asset_snapshot,
)

# ---------------------------------------------------------------------------
# Essential tools – required to reach the correct answer
# ---------------------------------------------------------------------------

@_make_tool
def get_schedule_id_by_description_tool(description: str) -> Optional[int]:
    """Return the *schedule_id* that matches ``description``.

    Args:
        description (str): Human-readable name of the disclosure schedule,
            e.g. "Capital Lease Obligations".

    Returns:
        Optional[int]: Numeric schedule identifier or ``None`` if no match
            exists.
    """
    return get_schedule_id_by_description(description)


@_make_tool
def get_payment_amount_tool(schedule_id: int, year_label: str) -> Optional[int]:
    """Return the payment amount for a specific year/bucket within a schedule.

    Args:
        schedule_id (int): ID obtained from
            ``get_schedule_id_by_description_tool``.
        year_label (str): Year or bucket label such as "2020" or
            "thereafter".

    Returns:
        Optional[int]: Amount in thousands of USD, or ``None`` if the row is
            absent.
    """
    return get_payment_amount(schedule_id, year_label)


@_make_tool
def get_summary_amount_tool(schedule_id: int, summary_label: str) -> Optional[int]:
    """Return the amount contained in a summary row of a schedule.

    Args:
        schedule_id (int): Identifier of the disclosure schedule.
        summary_label (str): Text of the summary row, e.g.
            "total minimum lease payments".

    Returns:
        Optional[int]: Amount in thousands of USD, or ``None`` if not found.
    """
    return get_summary_amount(schedule_id, summary_label)

# ---------------------------------------------------------------------------
# Exploratory / distraction tools (not required but useful for inspection)
# ---------------------------------------------------------------------------

@_make_tool
def list_all_schedule_descriptions_tool() -> List[str]:
    """List every disclosure-schedule description stored in the database.

    Args:
        None

    Returns:
        List[str]: Example – ["Capital Lease Obligations", "Retail Store Leases", ...].
    """
    return list_all_schedule_descriptions()


@_make_tool
def list_year_labels_for_schedule_tool(schedule_id: int) -> List[str]:
    """Return all year or bucket labels present in the given schedule.

    Args:
        schedule_id (int): Numeric identifier for the schedule whose labels
            you wish to inspect.

    Returns:
        List[str]: Year labels such as ["2016", "2017", "2018", "thereafter"].
    """
    return list_year_labels_for_schedule(schedule_id)


@_make_tool
def get_all_payments_for_schedule_tool(schedule_id: int) -> List[Tuple[str, int]]:
    """Return every ``(year_label, amount)`` pair for the designated schedule.

    Args:
        schedule_id (int): Numeric ID of the schedule to query.

    Returns:
        List[Tuple[str, int]]: Each tuple contains the year/bucket label and
            the corresponding amount in thousands of USD.
    """
    return get_all_payments_for_schedule(schedule_id)


@_make_tool
def get_lease_asset_snapshot_tool() -> List[Dict[str, Any]]:
    """Return a list of lease-asset snapshots (informational noise).

    Args:
        None

    Returns:
        List[Dict[str, Any]]: Each dict includes ``asset_name``,
            ``cost_basis``, and ``accumulated_depr`` fields.
    """
    return get_lease_asset_snapshot()

# ---------------------------------------------------------------------------
# Public registry of tools consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    get_schedule_id_by_description_tool,
    get_payment_amount_tool,
    get_summary_amount_tool,
    list_all_schedule_descriptions_tool,
    list_year_labels_for_schedule_tool,
    get_all_payments_for_schedule_tool,
    get_lease_asset_snapshot_tool,
]
