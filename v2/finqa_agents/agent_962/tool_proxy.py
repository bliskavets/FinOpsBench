from __future__ import annotations

"""tool_proxy.py

Expose the raw helpers in ``tools_augmented.py`` as *smolagents*-compatible
JSON-schema tools.  The public list ``TOOLS`` is imported by
``agent_runner.py``.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_year_id,
    get_transaction_type_id,
    get_annual_metric_amount,
    list_available_transaction_types,
    get_quarterly_metric,
    get_siv_summary,
)

# ---------------------------------------------------------------------------
# Core task tools
# ---------------------------------------------------------------------------


@_make_tool
def get_year_id_tool(calendar_year: int) -> Optional[int]:
    """Return the warehouse *year_id* for a calendar year.

    Args:
        calendar_year: Four-digit calendar year, e.g. ``2008``.

    Returns:
        The surrogate key ``year_id`` corresponding to *calendar_year*, or
        ``None`` when the year is missing from the database.
    """

    return get_year_id(calendar_year)


@_make_tool
def get_transaction_type_id_tool(type_name: str) -> Optional[int]:
    """Translate a metric label into its internal *type_id*.

    Args:
        type_name: The exact metric label, for example
            ``"proceeds from new securitizations"``.

    Returns:
        The internal surrogate key ``type_id`` for *type_name*, or ``None`` if
        the label does not exist in the warehouse.
    """

    return get_transaction_type_id(type_name)


@_make_tool
def get_annual_metric_amount_tool(year_id: int, type_id: int) -> Optional[float]:
    """Fetch the annual amount (in **billions of USD**) for one metric.

    Args:
        year_id: Surrogate key obtained via :pyfunc:`get_year_id_tool`.
        type_id: Surrogate key obtained via
            :pyfunc:`get_transaction_type_id_tool`.

    Returns:
        The amount expressed in billions of USD, or ``None`` if the row is
        absent.
    """

    return get_annual_metric_amount(year_id, type_id)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools
# ---------------------------------------------------------------------------


@_make_tool
def list_available_transaction_types_tool() -> List[str]:
    """List every metric label present in the data warehouse.

    Args:
        None

    Returns:
        An alphabetically sorted list of metric labels.
    """

    return list_available_transaction_types()


@_make_tool
def get_quarterly_metric_tool(year: int, quarter: int, type_name: str) -> Optional[float]:
    """Return the quarterly amount (in billions) for a metric.

    This helper is *not* required to solve the main task; it is provided as
    additional context and as a potential distraction.

    Args:
        year: Calendar year (e.g. ``2008``).
        quarter: Quarter number from 1 to 4.
        type_name: Metric label whose quarterly figure you want.

    Returns:
        The amount in billions of USD for the specified quarter, or ``None``
        when no matching row exists.
    """

    return get_quarterly_metric(year, quarter, type_name)


@_make_tool
def get_siv_summary_tool(siv_id: int) -> Optional[Tuple[float, float]]:
    """Return the debt outstanding for a Structured Investment Vehicle (SIV).

    Args:
        siv_id: Primary-key identifier of the SIV.

    Returns:
        A tuple ``(senior_debt_billion, junior_notes_billion)``.  If the SIV is
        not found, ``None`` is returned.
    """

    return get_siv_summary(siv_id)


# ---------------------------------------------------------------------------
# Export list consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    get_year_id_tool,
    get_transaction_type_id_tool,
    get_annual_metric_amount_tool,
    # –– noise / bonus tools ––
    list_available_transaction_types_tool,
    get_quarterly_metric_tool,
    get_siv_summary_tool,
]
