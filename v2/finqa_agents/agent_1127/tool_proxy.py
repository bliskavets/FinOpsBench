from __future__ import annotations

"""Tool-proxy layer exposing *tools_augmented.py* functions to smolagents.

The agent_runner.py script expects to `import TOOLS` from this module.  Each
function below is a thin wrapper around the corresponding primitive in
`tools_augmented.py` and is decorated with `@smolagents.tools.tool` so that
smolagents can discover and invoke it at runtime.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_acquisitions,
    get_acquisition_id_by_name,
    get_total_purchase_price,
    list_allocation_categories,
    get_category_id_by_name,
    get_allocation_amount,
    get_currency_for_acquisition,
    convert_to_usd,
)

###############################################################################
# Primary tools required to solve the target task                             #
###############################################################################


@_make_tool
def list_acquisitions_tool() -> List[str]:
    """Return the names of every acquisition stored in the synthetic database."""

    return list_acquisitions()


@_make_tool
def get_acquisition_id_by_name_tool(name: str) -> int:
    """Translate an acquisition name into its internal numeric identifier.

    Args:
        name: Full acquisition name as held in the database.
    Returns:
        Integer id corresponding to the supplied acquisition name.
    """

    return get_acquisition_id_by_name(name)


@_make_tool
def get_total_purchase_price_tool(acquisition_id: int) -> float:
    """Return total purchase price (in thousands) for the given acquisition.

    Args:
        acquisition_id: Internal id obtained from *get_acquisition_id_by_name_tool*.
    Returns:
        Total purchase price expressed in thousands of the reporting currency.
    """

    return get_total_purchase_price(acquisition_id)


@_make_tool
def list_allocation_categories_tool() -> List[str]:
    """List all allocation category names available in the reference table."""

    return list_allocation_categories()


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Translate a category name into its internal numeric identifier.

    Args:
        category_name: Exact text of the allocation category.
    Returns:
        Integer id for the category.
    """

    return get_category_id_by_name(category_name)


@_make_tool
def get_allocation_amount_tool(acquisition_id: int, category_id: int) -> float:
    """Return the amount (in thousands) allocated to a category for an acquisition.

    Args:
        acquisition_id: The acquisition's internal id.
        category_id:    The allocation category's internal id.
    Returns:
        Monetary amount in thousands; negative values are possible for liabilities.
    """

    return get_allocation_amount(acquisition_id, category_id)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution   #
###############################################################################


@_make_tool
def get_currency_for_acquisition_tool(acquisition_id: int) -> str:
    """Return the reporting currency code (e.g., 'USD', 'EUR') for an acquisition.

    Args:
        acquisition_id: Internal id of the acquisition.
    Returns:
        ISO currency code.
    """

    return get_currency_for_acquisition(acquisition_id)


@_make_tool
def convert_to_usd_tool(amount: float, currency: str, obs_date: str) -> float:
    """Convert *amount* from *currency* into USD using historical FX rates.

    Args:
        amount:   Monetary amount in the original currency (thousands).
        currency: ISO currency code of the original amount.
        obs_date: Observation date in `YYYY-MM-DD` format used to look up the FX rate.
    Returns:
        Amount converted to USD (thousands).
    """

    return convert_to_usd(amount, currency, obs_date)

###############################################################################
# The list consumed by agent_runner.py                                         #
###############################################################################

TOOLS = [
    list_acquisitions_tool,
    get_acquisition_id_by_name_tool,
    get_total_purchase_price_tool,
    list_allocation_categories_tool,
    get_category_id_by_name_tool,
    get_allocation_amount_tool,
    get_currency_for_acquisition_tool,
    convert_to_usd_tool,
]
