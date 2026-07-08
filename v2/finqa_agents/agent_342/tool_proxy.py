from __future__ import annotations

"""Tool-proxy module that exposes the same high-level helpers defined in
`tools_augmented.py`, but wrapped with the `@tool` decorator from the
*smolagents* library so that they can be consumed by a `ToolCallingAgent`.

The runner script (`agent_runner.py`) merely imports the ``TOOLS`` list from
this module and passes it to the agent constructor.  All the heavy lifting –
database access, business logic, etc. – lives in *tools_augmented.py*; this
file is only a light adapter layer.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_lease_categories,
    list_year_labels_for_category,
    get_lease_payment_amount,
    get_total_lease_payments_for_category,
    # The following two are *distractor* helpers but still exposed so that the
    # toolbox is identical to what the system-prompt advertises.
    list_locations,
    get_locations_for_category,
)

###############################################################################
# smolagents-compatible wrappers                                              #
###############################################################################

@_make_tool
def list_lease_categories_tool() -> List[str]:
    """Return all lease payment *category* names stored in the database."""

    return list_lease_categories()


@_make_tool
def list_year_labels_for_category_tool(category_name: str) -> List[str]:
    """Return all year labels that have scheduled payments for *category_name*.

    Args:
        category_name: Name of the lease category (e.g. "Operating").

    Returns:
        A list of year-label strings such as ["2007", "2008", ...].
    """

    return list_year_labels_for_category(category_name)


@_make_tool
def get_lease_payment_amount_tool(category_name: str, year_label: str) -> int:
    """Return the payment amount (in thousands USD) for the given inputs.

    Args:
        category_name: Lease category (e.g. "Operating").
        year_label:    Year label (e.g. "2008" or "2012 and thereafter").

    Returns:
        The payment amount expressed in thousands of U.S. dollars.
    """

    return get_lease_payment_amount(category_name, year_label)


@_make_tool
def get_total_lease_payments_for_category_tool(category_name: str) -> int:
    """Return the *total* of all scheduled payments for *category_name*.

    Args:
        category_name: Lease category whose aggregate you need.

    Returns:
        Sum of payments across all years (thousands of dollars).
    """

    return get_total_lease_payments_for_category(category_name)


###############################################################################
# Supplementary / distraction tools – not required for the optimal solution  #
###############################################################################

@_make_tool
def list_locations_tool() -> List[str]:
    """List the names of all facilities/locations stored in the database."""

    return list_locations()


@_make_tool
def get_locations_for_category_tool(category_name: str) -> List[str]:
    """Return location names linked to payments in *category_name*.

    Args:
        category_name: Name of the lease category of interest.

    Returns:
        A list of location names.
    """

    return get_locations_for_category(category_name)


# ----------------------------------------------------------------------------
# The list consumed by `agent_runner.py`                                      
# ----------------------------------------------------------------------------

TOOLS = [
    list_lease_categories_tool,
    list_year_labels_for_category_tool,
    get_lease_payment_amount_tool,
    get_total_lease_payments_for_category_tool,
    list_locations_tool,
    get_locations_for_category_tool,
]
