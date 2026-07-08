from __future__ import annotations

"""tool_proxy.py

Expose the finance-domain helper functions contained in *tools_augmented.py*
as *smolagents* tools.  The external ``agent_runner.py`` script imports the
``TOOLS`` list defined at module level and injects it into a
``ToolCallingAgent``.

Every wrapper must include an ``Args`` block that documents **all** parameters,
otherwise *smolagents* cannot auto-generate the JSON schema that is required
for function-calling LLMs.  The previous version failed that requirement for a
couple of helpers – this revision fixes the docstrings accordingly.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    # Core helpers (sufficient to answer the task)
    get_category_id,
    get_year_id,
    get_payment_amount,
    get_total_metric,
    # Supplementary / exploratory helpers (noise for the agent)
    list_lease_categories,
    list_year_labels,
    get_all_metrics_for_category,
    list_payments_for_category,
    get_debt_maturity,
)

###############################################################################
# Core helper wrappers
###############################################################################


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a lease *category_name* to its internal numeric ID.

    Args:
        category_name: Human-readable lease category (e.g. ``"capital_lease"``).

    Returns:
        The surrogate key value used inside the database.
    """

    return get_category_id(category_name)


@_make_tool
def get_year_id_tool(year_label: str) -> int:
    """Return the internal numeric ID for *year_label*.

    Args:
        year_label: Calendar bucket such as ``"2016"`` or ``"thereafter"``.

    Returns:
        The year’s surrogate key value from the reference table.
    """

    return get_year_id(year_label)


@_make_tool
def get_payment_amount_tool(category_id: int, year_id: int) -> int:
    """Fetch the scheduled lease payment for *(category_id, year_id)*.

    Args:
        category_id: ID obtained via :pyfunc:`get_category_id_tool`.
        year_id: ID obtained via :pyfunc:`get_year_id_tool`.

    Returns:
        Payment amount in *thousands* of U.S. dollars.
    """

    return get_payment_amount(category_id, year_id)


@_make_tool
def get_total_metric_tool(category_id: int, metric_name: str) -> int:
    """Retrieve an aggregated metric for a lease category.

    Args:
        category_id: Lease category ID.
        metric_name: Name of the metric (e.g. ``"total_minimum_lease_payments"``).

    Returns:
        Metric value (thousands of U.S. dollars).
    """

    return get_total_metric(category_id, metric_name)

###############################################################################
# Supplementary / distraction tool wrappers
###############################################################################


@_make_tool
def list_lease_categories_tool() -> List[str]:
    """Return all lease categories present in the database.

    Args:
    Returns:
        Alphabetically-sorted list of lease category names.
    """

    return list_lease_categories()


@_make_tool
def list_year_labels_tool() -> List[str]:
    """List every year or bucket label stored in the calendar reference table.

    Args:
    Returns:
        List of labels such as ``["2012", "2013", ..., "thereafter"]``.
    """

    return list_year_labels()


@_make_tool
def get_all_metrics_for_category_tool(category_name: str) -> List[Tuple[str, int]]:
    """Return every summary metric and value for *category_name*.

    Args:
        category_name: Human-readable lease category (e.g. ``"capital_lease"``).

    Returns:
        List of tuples ``(metric_name, amount_thous)``.
    """

    return get_all_metrics_for_category(category_name)


@_make_tool
def list_payments_for_category_tool(category_name: str) -> Dict[str, int]:
    """Obtain the full payment schedule for *category_name*.

    Args:
        category_name: Lease category for which to list scheduled payments.

    Returns:
        Mapping ``{year_label: amount_thous}`` where *amount_thous* is in
        thousands of U.S. dollars.
    """

    return list_payments_for_category(category_name)


@_make_tool
def get_debt_maturity_tool(year_label: str) -> int:
    """Return the amount of long-term *debt* maturing in *year_label* (decoy).

    Args:
        year_label: Fiscal year bucket (e.g. ``"2016"``).

    Returns:
        Debt maturity amount expressed in thousands of U.S. dollars.
    """

    return get_debt_maturity(year_label)

###############################################################################
# The public list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    # Core tools
    get_category_id_tool,
    get_year_id_tool,
    get_payment_amount_tool,
    get_total_metric_tool,
    # Supplementary / noise tools
    list_lease_categories_tool,
    list_year_labels_tool,
    get_all_metrics_for_category_tool,
    list_payments_for_category_tool,
    get_debt_maturity_tool,
]

__all__ = ["TOOLS"]