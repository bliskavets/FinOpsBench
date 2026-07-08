from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions in *tools_augmented.py* as callable tools for the
`smolagents` library.  Each wrapper is decorated with `@tool` (imported as
`_make_tool`) **and** contains fully-specified docstrings so that *smolagents*
can automatically build a JSON schema for every tool.

The resulting list `TOOLS` is what `agent_runner.py` imports when it constructs
its `ToolCallingAgent` instance.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain functions (imported from the synthetic toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_names as _list_all_company_names,
    list_all_acquisitions as _list_all_acquisitions,
    get_acquisition_id_from_target as _get_acquisition_id_from_target,
    list_all_allocation_items as _list_all_allocation_items,
    get_purchase_price_item_amount as _get_purchase_price_item_amount,
    get_total_purchase_price_local as _get_total_purchase_price_local,
    get_acquisition_currency as _get_acquisition_currency,
    get_total_purchase_price_usd as _get_total_purchase_price_usd,
    calculate_percentage as _calculate_percentage,
    get_fx_rate_for_date as _get_fx_rate_for_date,
)

###############################################################################
# Tool wrappers – each delegates 1-for-1 to the underlying implementation     #
###############################################################################


@_make_tool
def list_all_company_names() -> List[str]:
    """Return every legal company name stored in the database.

    Returns:
        A list of company names sorted alphabetically (A → Z).
    """

    return _list_all_company_names()


@_make_tool
def list_all_acquisitions() -> List[str]:
    """Return a human-readable description of every acquisition.

    Each string is formatted as "Acquirer → Target".

    Returns:
        List of description strings, one per acquisition.
    """

    return _list_all_acquisitions()


@_make_tool
def get_acquisition_id_from_target(target_company_name: str) -> Optional[int]:
    """Resolve the internal acquisition identifier for a *target* company.

    Args:
        target_company_name: Full legal name of the company that was acquired
            (case-insensitive match).

    Returns:
        The integer `acquisitions.id` value if the transaction exists,
        otherwise ``None``.
    """

    return _get_acquisition_id_from_target(target_company_name)


@_make_tool
def list_all_allocation_items(acquisition_id: int) -> List[str]:
    """List every purchase-price allocation line recorded for a deal.

    Args:
        acquisition_id: Primary-key identifier of the acquisition whose
            allocation schedule should be inspected.

    Returns:
        A list of item names (strings) appearing in the allocation schedule.
    """

    return _list_all_allocation_items(acquisition_id)


@_make_tool
def get_purchase_price_item_amount(acquisition_id: int, item_name: str) -> Optional[float]:
    """Fetch the amount assigned to a specific allocation line.

    Args:
        acquisition_id: Primary-key identifier of the acquisition.
        item_name:      Exact name of the allocation line (case-insensitive).

    Returns:
        Numeric amount (in millions of *local* currency units) or ``None`` if
        the item does not exist for this deal.
    """

    return _get_purchase_price_item_amount(acquisition_id, item_name)


@_make_tool
def get_total_purchase_price_local(acquisition_id: int) -> Optional[float]:
    """Return the total purchase price expressed in the deal’s original currency.

    Args:
        acquisition_id: Primary-key identifier of the acquisition.

    Returns:
        Total purchase price (in millions of local currency) or ``None`` if the
        acquisition cannot be found.
    """

    return _get_total_purchase_price_local(acquisition_id)


@_make_tool
def get_acquisition_currency(acquisition_id: int) -> Optional[str]:
    """Return the ISO currency code for the specified acquisition.

    Args:
        acquisition_id: Primary-key identifier of the acquisition.

    Returns:
        The currency code (e.g. "USD", "EUR") or ``None`` if the acquisition
        is unknown.
    """

    return _get_acquisition_currency(acquisition_id)


@_make_tool
def get_total_purchase_price_usd(acquisition_id: int) -> Optional[float]:
    """Return the total purchase price converted to USD.

    Args:
        acquisition_id: Primary-key identifier of the acquisition.

    Returns:
        Total purchase price in millions of USD (FX conversion handled
        automatically) or ``None`` if data is missing.
    """

    return _get_total_purchase_price_usd(acquisition_id)


@_make_tool
def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Format a fraction as a percentage string.

    Args:
        part:     Numerator of the ratio.
        whole:    Denominator of the ratio.
        decimals: Number of digits after the decimal point to include in the
            formatted output (default = 1).

    Returns:
        String such as "82.8%".
    """

    return _calculate_percentage(part, whole, decimals)


@_make_tool
def get_fx_rate_for_date(fx_date: str, currency: str) -> Optional[float]:
    """Fetch the stored FX rate (currency → USD) for a given date.

    Args:
        fx_date:  Calendar date in ISO format (YYYY-MM-DD).
        currency: ISO currency code, e.g. "EUR".

    Returns:
        The USD conversion rate for that currency/date pair, or ``None`` if the
        database contains no matching row.
    """

    return _get_fx_rate_for_date(fx_date, currency)


# ---------------------------------------------------------------------------
# The list imported by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_company_names,
    list_all_acquisitions,
    get_acquisition_id_from_target,
    list_all_allocation_items,
    get_purchase_price_item_amount,
    get_total_purchase_price_local,
    get_acquisition_currency,
    get_total_purchase_price_usd,
    calculate_percentage,
    get_fx_rate_for_date,
]
