from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes a thin, *smolagents*–compatible wrapper around the helper
functions defined in *tools_augmented.py*.  Each wrapper has a **complete
Google-style docstring** so that `smolagents.tools.tool()` can derive the JSON
schema that is required for automatic tool-calling.

The wrapped helpers give an agent everything it needs to solve the Grand Gulf
lease question, while a couple of additional (potentially distracting)
utilities are also provided to mirror the original environment.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_leases as _list_available_leases,
    get_lease_id_by_name as _get_lease_id_by_name,
    list_payment_year_labels_for_lease as _list_payment_year_labels_for_lease,
    get_payment_amount_for_year as _get_payment_amount_for_year,
    get_earliest_numeric_payment_year_for_lease as _get_earliest_numeric_payment_year_for_lease,
    get_total_future_payments_for_lease as _get_total_future_payments_for_lease,
    get_consolidated_total_future_payments as _get_consolidated_total_future_payments,
    get_implicit_rate_for_lease as _get_implicit_rate_for_lease,
)

###############################################################################
# Core tools – required for the optimal reasoning chain                       #
###############################################################################


@_make_tool
def list_available_leases() -> List[str]:
    """Return every lease name stored in the synthetic finance database.

    Returns:
        A list of strings – each string is a *lease_name* value from the
        `leases` table, sorted by `lease_id` ascending.
    """

    return _list_available_leases()


@_make_tool
def get_lease_id_by_name(lease_name: str) -> int:  # noqa: D401
    """Resolve a lease name to its numeric primary key.

    Args:
        lease_name: The exact name of a lease as obtained from
            `list_available_leases()`.

    Returns:
        The integer `lease_id` corresponding to *lease_name*.
    """

    return _get_lease_id_by_name(lease_name)


@_make_tool
def list_payment_year_labels_for_lease(lease_id: int) -> List[str]:
    """Return all *payment_year_label* values that exist for a lease.

    Args:
        lease_id: Numeric identifier obtained from `get_lease_id_by_name()`.

    Returns:
        A list of labels such as "2018", "2019", "years thereafter", "total",
        etc., sorted with numeric years first (ascending) followed by the
        remaining text labels.
    """

    return _list_payment_year_labels_for_lease(lease_id)


@_make_tool
def get_payment_amount_for_year(lease_id: int, year_label: str) -> int:  # noqa: D401
    """Return the amount (in **thousands of USD**) scheduled for a year label.

    Args:
        lease_id: Numeric lease identifier.
        year_label: The *payment_year_label* of interest (e.g., "2018",
            "years thereafter", or "total").

    Returns:
        The amount, expressed in **thousands of dollars**, for the specified
        row.
    """

    return _get_payment_amount_for_year(lease_id, year_label)


@_make_tool
def get_earliest_numeric_payment_year_for_lease(lease_id: int) -> int:
    """Return the earliest (minimum) 4-digit payment year for a lease.

    Args:
        lease_id: Numeric lease identifier.

    Returns:
        The earliest numeric year (e.g., 2018) that appears in the lease’s
        payment schedule.
    """

    return _get_earliest_numeric_payment_year_for_lease(lease_id)


@_make_tool
def get_total_future_payments_for_lease(lease_id: int) -> int:
    """Return the *total* future minimum lease payments for a lease.

    Args:
        lease_id: Numeric lease identifier.

    Returns:
        The amount labelled "total" in **thousands of dollars** for that
        lease’s future minimum lease payments schedule.
    """

    return _get_total_future_payments_for_lease(lease_id)

###############################################################################
# Supplementary / distraction tools – not essential for the ideal solution    #
###############################################################################


@_make_tool
def get_consolidated_total_future_payments() -> int:  # noqa: D401
    """Return the grand total of future payments across *all* leases.

    This figure is *not* needed for the target calculation but may be useful
    for exploratory analysis.

    Returns:
        The sum of the "total" rows for every lease in the database,
        expressed in thousands of USD.
    """

    return _get_consolidated_total_future_payments()


@_make_tool
def get_implicit_rate_for_lease(lease_id: int) -> float:  # noqa: D401
    """Return the implicit annual percentage rate (APR %) for a lease.

    Args:
        lease_id: Numeric lease identifier.

    Returns:
        The floating-point implicit rate, e.g., 5.13.
    """

    return _get_implicit_rate_for_lease(lease_id)

###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_available_leases,
    get_lease_id_by_name,
    list_payment_year_labels_for_lease,
    get_payment_amount_for_year,
    get_earliest_numeric_payment_year_for_lease,
    get_total_future_payments_for_lease,
    get_consolidated_total_future_payments,
    get_implicit_rate_for_lease,
]
