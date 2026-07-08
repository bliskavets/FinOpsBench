from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in ``tools_augmented.py``
through the *smolagents* tool-calling interface so that they can be consumed
by ``agent_runner.py``.

Each wrapper is decorated with ``@_make_tool`` (aliased from
``smolagents.tools.tool``), which converts a normal Python function into a
``Tool`` object understood by *smolagents*.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain logic – imported from our synthetic finance toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    list_company_leases,
    get_lease_total_future_payments,
    get_lease_component_amount,
    get_annual_lease_payment_schedule,
    calculate_interest_percentage,
)

###############################################################################
# Wrapper functions (one per public tool)
###############################################################################

@_make_tool
def list_company_names_tool() -> List[str]:
    """Return the names of **all** companies stored in the database."""
    return list_company_names()


@_make_tool
def list_company_leases_tool(company_name: str) -> List[str]:
    """List a company’s lease agreements (asset names).

    Args:
        company_name: Exact name of the company whose leases you wish to list.

    Returns:
        A list of asset names (strings) corresponding to the company’s lease
        agreements.
    """
    return list_company_leases(company_name)


@_make_tool
def get_lease_total_future_payments_tool(company_name: str, asset_name: str) -> int:
    """Fetch the *total* future minimum lease payments for a lease.

    Args:
        company_name: Name of the company.
        asset_name:   Asset identifier / lease name (e.g., "Waterford 3").

    Returns:
        Total future minimum lease payments expressed in **thousands of US
        dollars**.
    """
    return get_lease_total_future_payments(company_name, asset_name)


@_make_tool
def get_lease_component_amount_tool(
    company_name: str, asset_name: str, component_type: str
) -> int:
    """Retrieve the monetary amount of a particular lease-payment component.

    Args:
        company_name:   Company involved in the lease.
        asset_name:     Asset under lease.
        component_type: Component name (e.g., "interest", "principal").
                        Case-insensitive.

    Returns:
        Amount (in **thousands of US dollars**) attributed to the selected
        component.
    """
    return get_lease_component_amount(company_name, asset_name, component_type)


@_make_tool
def get_annual_lease_payment_schedule_tool(company_name: str, asset_name: str) -> List[Dict]:
    """Return the granular year-by-year payment schedule for a lease.

    Args:
        company_name: Name of the company.
        asset_name:   Asset / lease identifier.

    Returns:
        A list of dictionaries with keys ``year_label`` and
        ``amount_thousands``.
    """
    return get_annual_lease_payment_schedule(company_name, asset_name)


@_make_tool
def calculate_interest_percentage_tool(company_name: str, asset_name: str) -> float:
    """Compute *interest ÷ total* for a lease and return the percentage.

    Args:
        company_name: Name of the company.
        asset_name:   Asset identifier for the lease.

    Returns:
        Percentage of total future payments that represents interest (float).
    """
    return calculate_interest_percentage(company_name, asset_name)

###############################################################################
# Exported list – imported by agent_runner.py                                 #
###############################################################################

TOOLS = [
    list_company_names_tool,
    list_company_leases_tool,
    get_lease_total_future_payments_tool,
    get_lease_component_amount_tool,
    get_annual_lease_payment_schedule_tool,
    calculate_interest_percentage_tool,
]
