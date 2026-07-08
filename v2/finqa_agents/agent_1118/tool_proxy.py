from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A light-weight *adapter* that exposes the helpers contained in
``tools_augmented.py`` as callable smolagents tools.  The list `TOOLS`
exported at the bottom is what `agent_runner.py` dynamically imports and
feeds into a ``ToolCallingAgent`` instance.

Nothing domain-specific is implemented here – every wrapper is just a thin
layer that delegates to the real implementation in *tools_augmented* while
adding the ``@smolagents.tools.tool`` decorator so that the library can
build a JSON schema for each callable.
"""

from typing import List

from smolagents.tools import tool as _make_tool

import tools_augmented as _t  # underlying implementation layer

###############################################################################
# Core analytical tools (required for the benchmark)                           #
###############################################################################


@_make_tool
def get_year_id_tool(year_label: str) -> int:  # noqa: D401 – concise name
    """Return the surrogate key associated with a fiscal-year label.

    Args:
        year_label: Human-readable fiscal-year label exactly as it appears in
            the disclosure schedule – for example "2016", "2017", or
            "later years".

    Returns:
        Integer surrogate key that uniquely identifies the requested fiscal
        year inside the database.
    """

    return _t.get_year_id(year_label)


@_make_tool
def get_lease_type_id_tool(lease_type_name: str) -> int:
    """Return the surrogate key for a given lease-type name.

    Args:
        lease_type_name: Lease category name – typically "operating" or
            "capital", although other values may exist in the database.

    Returns:
        Integer surrogate key that uniquely identifies the lease type.
    """

    return _t.get_lease_type_id(lease_type_name)


@_make_tool
def get_scheduled_payment_millions_tool(year_label: str, lease_type_name: str) -> float:
    """Fetch the scheduled minimum lease payment (in millions).

    Args:
        year_label: Fiscal year for which the payment is scheduled (e.g.
            "2016").
        lease_type_name: Lease category of interest (e.g. "operating" or
            "capital").

    Returns:
        Scheduled minimum lease payment expressed in *millions* of U.S.
        dollars for the specified (year, lease-type) pair.
    """

    return _t.get_scheduled_payment_millions(year_label, lease_type_name)


@_make_tool
def get_payment_summary_amount_tool(lease_type_name: str, category: str) -> float:
    """Retrieve an aggregated payment amount (in millions).

    Args:
        lease_type_name: Lease category such as "operating" or "capital".
        category: Summary metric to fetch – for example
            "total_minimum_payments", "present_value", or
            "interest_component".

    Returns:
        Requested summary amount expressed in millions of U.S. dollars.
    """

    return _t.get_payment_summary_amount(lease_type_name, category)

###############################################################################
# Supplementary / distraction tools – NOT required for the optimal solution    #
###############################################################################


@_make_tool
def get_present_value_of_minimum_payments_tool(lease_type_name: str) -> float:
    """Return the present-value metric for a given lease type.

    Args:
        lease_type_name: Lease category name – e.g. "operating" or "capital".

    Returns:
        Present value of the minimum lease payments for the specified lease
        type, expressed in millions of U.S. dollars.  This metric is *not*
        required to answer the benchmark question; it exists only to increase
        the search space.
    """

    return _t.get_present_value_of_minimum_payments(lease_type_name)


@_make_tool
def get_interest_component_of_minimum_payments_tool(lease_type_name: str) -> float:
    """Return the interest component embedded in aggregate lease payments.

    Args:
        lease_type_name: Lease category ("operating", "capital", etc.).

    Returns:
        Portion of aggregate lease payments that is attributable to interest
        (millions of U.S. dollars).  Provided as a distraction.
    """

    return _t.get_interest_component_of_minimum_payments(lease_type_name)


@_make_tool
def list_asset_classes_for_lease_type_tool(lease_type_name: str) -> List[str]:
    """List the asset classes associated with a lease type.

    Args:
        lease_type_name: Lease category whose asset classes you wish to view.

    Returns:
        A list of asset-class names (e.g. "locomotive", "freight car") linked
        to the specified lease type.  This information is irrelevant to the
        benchmark calculation.
    """

    return _t.list_asset_classes_for_lease_type(lease_type_name)


@_make_tool
def get_total_scheduled_payment_for_year_tool(year_label: str, lease_types: List[str]) -> float:
    """Return combined scheduled payments for a year across several lease types.

    Args:
        year_label: Fiscal year whose scheduled payments you wish to sum.
        lease_types: List of lease-type names (e.g. ["operating", "capital"]).

    Returns:
        Sum of scheduled payments (in millions of U.S. dollars) for the given
        year across all specified lease types.
    """

    return _t.get_total_scheduled_payment_for_year(year_label, lease_types)

###############################################################################
# Public export consumed by *agent_runner.py*                                  #
###############################################################################

TOOLS = [
    get_year_id_tool,
    get_lease_type_id_tool,
    get_scheduled_payment_millions_tool,
    get_payment_summary_amount_tool,
    get_present_value_of_minimum_payments_tool,
    get_interest_component_of_minimum_payments_tool,
    list_asset_classes_for_lease_type_tool,
    get_total_scheduled_payment_for_year_tool,
]
