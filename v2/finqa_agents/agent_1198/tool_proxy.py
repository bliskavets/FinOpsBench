from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-database helper functions as *smolagents* tools.
Each wrapper ONLY adds a compliant docstring and the ``@tool`` decorator –
no extra business logic is introduced.  The wrappers satisfy the docstring
requirements enforced by *smolagents* (all parameters must be documented).
"""

from typing import List

from smolagents.tools import tool as _make_tool  # Decorator required by smolagents

# Domain-specific helpers ---------------------------------------------------
from tools_augmented import (
    list_rent_years,
    list_rent_types_for_year,
    get_rent_amount_thousand,
    get_total_rent_for_year_thousand,
    get_lease_total_thousand,
    convert_thousand_to_million,
    # ––– decoys / non-essential helpers –––
    get_finance_lease_total_thousand,
    get_capital_lease_total_thousand,
    get_average_component_rent_thousand,
)

###############################################################################
# Primary task tools                                                          #
###############################################################################


@_make_tool
def list_rent_years_tool() -> List[int]:
    """Return every fiscal year that has any recorded rent-expense entries.

    Args:
        None
    Returns:
        A list of fiscal years (e.g. ``[2006, 2007, 2008, 2009]``).
    """

    return list_rent_years()


@_make_tool
def list_rent_types_for_year_tool(year: int) -> List[str]:
    """Return the rent component categories that exist for *year*.

    Args:
        year: Fiscal year of interest (for example ``2008``).
    Returns:
        A list of component names such as ``["headquarters", "warehouse"]``.
    """

    return list_rent_types_for_year(year)


@_make_tool
def get_rent_amount_thousand_tool(year: int, rent_type: str) -> float:
    """Return the amount (in **thousands** of USD) for one rent component.

    Args:
        year:   Fiscal year, e.g. ``2007``.
        rent_type: Component name returned by
            :pyfunc:`list_rent_types_for_year_tool` (e.g. ``"warehouse"``).
    Returns:
        Monetary amount expressed in thousands of US dollars.
    """

    return get_rent_amount_thousand(year, rent_type)


@_make_tool
def get_total_rent_for_year_thousand_tool(year: int) -> float:
    """Return the **total** rent for *year* (units: thousands of USD).

    Args:
        year: Fiscal year end (e.g. ``2006``).
    Returns:
        Sum of all rent components recorded for *year*, still in thousands.
    """

    return get_total_rent_for_year_thousand(year)


@_make_tool
def get_lease_total_thousand_tool(category: str = "operating") -> float:
    """Return future-minimum lease payments for the given *category*.

    Args:
        category: Lease category name – typically ``"operating"`` but may be
            ``"finance"`` or ``"capital"``.
    Returns:
        Amount in thousands of US dollars representing the future-minimum
        lease payments for *category*.
    """

    return get_lease_total_thousand(category)


@_make_tool
def convert_thousand_to_million_tool(amount_thousand: float) -> float:
    """Convert a monetary value from thousands → millions of US dollars.

    Args:
        amount_thousand: Value expressed in thousands of dollars.
    Returns:
        The same value expressed in millions of dollars.
    """

    return convert_thousand_to_million(amount_thousand)

###############################################################################
# Decoy / distraction tools                                                   #
###############################################################################


@_make_tool
def get_finance_lease_total_thousand_tool() -> float:
    """Return future-minimum lease payments for **finance** leases (decoy).

    Args:
        None
    Returns:
        Amount in thousands of US dollars for finance-lease obligations.
    """

    return get_finance_lease_total_thousand()


@_make_tool
def get_capital_lease_total_thousand_tool() -> float:
    """Return future-minimum lease payments for **capital** leases (decoy).

    Args:
        None
    Returns:
        Amount in thousands of US dollars for capital-lease obligations.
    """

    return get_capital_lease_total_thousand()


@_make_tool
def get_average_component_rent_thousand_tool(year: int) -> float:
    """Return the average rent-component size for *year* (units: thousands).

    Args:
        year: Fiscal year to inspect.
    Returns:
        Average amount (in thousands of USD) across all rent components
        recorded for the specified year.
    """

    return get_average_component_rent_thousand(year)

# ---------------------------------------------------------------------------
# List of tool objects imported by *agent_runner.py*                          
# ---------------------------------------------------------------------------

TOOLS = [
    # Core helpers
    list_rent_years_tool,
    list_rent_types_for_year_tool,
    get_rent_amount_thousand_tool,
    get_total_rent_for_year_thousand_tool,
    get_lease_total_thousand_tool,
    convert_thousand_to_million_tool,
    # Decoys
    get_finance_lease_total_thousand_tool,
    get_capital_lease_total_thousand_tool,
    get_average_component_rent_thousand_tool,
]
