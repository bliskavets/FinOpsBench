from __future__ import annotations

"""Proxy module that exposes the *actual* helper functions in
`tools_augmented.py` as smolagent-compatible Tool objects.

The file is intentionally lightweight: it merely wraps the underlying Python
helpers with the `@tool` decorator and then publishes them via the TOOLS
list so that `agent_runner.py` can import them.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export the domain helpers from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_lease_type_id,
    get_year_label_id,
    get_lease_payment_amount,
    compute_percentage,
    list_all_year_labels_for_lease_type,
    list_asset_categories,
    get_random_asset_description,
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def get_lease_type_id_tool(lease_type_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a given lease type.

    Args:
        lease_type_name: Human-readable lease-type name (e.g. "operating").

    Returns:
        Numeric primary-key id inside the database.
    """

    return get_lease_type_id(lease_type_name)


@_make_tool
def get_year_label_id_tool(label: str) -> int:  # noqa: D401
    """Translate a disclosure year-label into its internal identifier.

    Args:
        label: Year label such as "2010" or "total minimum lease payments".

    Returns:
        Numeric id of the requested year label.
    """

    return get_year_label_id(label)


@_make_tool
def get_lease_payment_amount_tool(lease_type_id: int, year_label_id: int) -> int:  # noqa: D401,E501
    """Return the scheduled payment amount (in millions of USD).

    Args:
        lease_type_id: Id obtained via *get_lease_type_id_tool*.
        year_label_id: Id obtained via *get_year_label_id_tool*.

    Returns:
        Amount in millions of dollars.
    """

    return get_lease_payment_amount(lease_type_id, year_label_id)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:  # noqa: D401,E501
    """Compute a ratio as a formatted percentage string.

    Args:
        numerator: Value representing the part.
        denominator: Value representing the whole.
        decimals: Number of decimal places in the output string.

    Returns:
        Percentage string (e.g. "10.8%").
    """

    return compute_percentage(numerator, denominator, decimals)


@_make_tool
def list_all_year_labels_for_lease_type_tool(lease_type_id: int) -> List[Tuple[str, int]]:  # noqa: D401,E501
    """List every (year-label, amount) pair for a lease type.

    Args:
        lease_type_id: Numeric id of the lease type.

    Returns:
        A list of tuples [(label, amount_millions), ...].
    """

    return list_all_year_labels_for_lease_type(lease_type_id)


# ---------------------------------------------------------------------------
# Distraction / optional tools – not required but exported for completeness
# ---------------------------------------------------------------------------


@_make_tool
def list_asset_categories_tool() -> List[str]:  # noqa: D401
    """Return all asset-category names (irrelevant to the main task)."""

    return list_asset_categories()


@_make_tool
def get_random_asset_description_tool(category_name: str) -> Optional[str]:  # noqa: D401,E501
    """Return a random asset description within the chosen category.

    Args:
        category_name: Name of the asset category (e.g. "locomotives").

    Returns:
        Description string or *None* if none exist.
    """

    return get_random_asset_description(category_name)


###############################################################################
# Public export consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    get_lease_type_id_tool,
    get_year_label_id_tool,
    get_lease_payment_amount_tool,
    compute_percentage_tool,
    list_all_year_labels_for_lease_type_tool,
    # Optional / noise tools below
    list_asset_categories_tool,
    get_random_asset_description_tool,
]
