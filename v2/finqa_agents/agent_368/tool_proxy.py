from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the exact same helper functions that live in *tools_augmented.py* but
wrapped with the `@tool` decorator from *smolagents* so that
`agent_runner.py` can simply import the list ``TOOLS``.

The *smolagents* decorator is fairly strict: every wrapped function **must**
carry a docstring that documents *all* of its parameters (and preferably the
return value).  Missing parameter descriptions will raise a
`DocstringParsingException` at import time – which is what happened in the
previous version for `compute_difference_tool`.

This version fixes that by providing full Google-style docstrings for **all**
wrappers.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
#  Domain-specific logic imported from tools_augmented.py                     
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_location_id,
    get_cash_category_id,
    list_available_years,
    get_cash_amount_billion,
    compute_difference,
    get_exchange_rate,
    list_holidays,
)

###############################################################################
#  Tool wrappers                                                              #
###############################################################################

@_make_tool
def get_location_id_tool(location_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a *location*.

    Args:
        location_name: Human-readable name of the location (e.g. "Foreign Subsidiaries").

    Returns:
        ``location_id`` that uniquely identifies the location inside the database.
    """
    return get_location_id(location_name)


@_make_tool
def get_cash_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a cash / investment *category*.

    Args:
        category_name: Category name such as "Cash, Cash Equivalents & Marketable Securities".

    Returns:
        ``category_id`` that uniquely identifies the cash category inside the database.
    """
    return get_cash_category_id(category_name)


@_make_tool
def list_available_years_tool(location_id: int, category_id: int) -> List[int]:  # noqa: D401
    """List fiscal years that have data for a *(location, category)* pair.

    Args:
        location_id: Identifier obtained from ``get_location_id_tool``.
        category_id: Identifier obtained from ``get_cash_category_id_tool``.

    Returns:
        Ascending list of fiscal-year integers (e.g. ``[2010, 2011, 2012]``).
    """
    return list_available_years(location_id, category_id)


@_make_tool
def get_cash_amount_billion_tool(
    fiscal_year: int, location_id: int, category_id: int
) -> float:  # noqa: D401
    """Retrieve the cash amount (in **billions USD**) for the specified keys.

    Args:
        fiscal_year: Fiscal year of interest (e.g. ``2012``).
        location_id: Location identifier as returned by ``get_location_id_tool``.
        category_id: Cash category identifier as returned by ``get_cash_category_id_tool``.

    Returns:
        Cash amount expressed in **billions of U.S. dollars**.
    """
    return get_cash_amount_billion(fiscal_year, location_id, category_id)


@_make_tool
def compute_difference_tool(newer_amount: float, older_amount: float) -> float:  # noqa: D401
    """Compute the rounded difference ``newer_amount − older_amount``.

    Args:
        newer_amount: Monetary amount (billions USD) for the more recent period.
        older_amount: Monetary amount (billions USD) for the earlier period.

    Returns:
        Difference **in billions USD**, rounded to one decimal place. A positive
        number indicates an *increase* while a negative number indicates a *decrease*.
    """
    return compute_difference(newer_amount, older_amount)

###############################################################################
#  Supplementary / decoy tools                                                #
###############################################################################

@_make_tool
def get_exchange_rate_tool(date: str, currency: str) -> float:  # noqa: D401
    """Return the USD→currency exchange rate for a given date (decoy).

    Args:
        date: ISO date string ``YYYY-MM-DD``.
        currency: Target currency code – either ``"EUR"`` or ``"GBP"``.

    Returns:
        Floating-point exchange rate.
    """
    return get_exchange_rate(date, currency)


@_make_tool
def list_holidays_tool(country: str, year: int) -> List[str]:  # noqa: D401
    """List public holidays for *country* in *year* (decoy).

    Args:
        country: ISO country code (e.g. ``"US"``).
        year:   Four-digit calendar year.

    Returns:
        List of holiday names occurring in that year for the country.
    """
    return list_holidays(country, year)

###############################################################################
#  Public list of tool objects – imported by *agent_runner.py*                #
###############################################################################

TOOLS = [
    get_location_id_tool,
    get_cash_category_id_tool,
    list_available_years_tool,
    get_cash_amount_billion_tool,
    compute_difference_tool,
    get_exchange_rate_tool,  # decoy
    list_holidays_tool,      # decoy
]
