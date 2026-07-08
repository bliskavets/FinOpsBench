from __future__ import annotations

"""tool_proxy.py – exposes database helper functions as *smolagents* tools.

The agent_runner.py script expects a module-level variable called ``TOOLS`` that
is a list of *smolagents* ``Tool`` objects.  We obtain those ``Tool`` objects by
wrapping the low-level helpers in tools_augmented.py with the
``@smolagents.tools.tool`` decorator (aliased here as ``@_make_tool``).
"""

from typing import List, Dict, Tuple, Any

from smolagents.tools import tool as _make_tool  # type: ignore – provided at runtime

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_obligation_categories,
    get_category_id,
    get_total_for_category_id,
    get_payment_buckets,
    get_contractual_obligations_total,
    # The following two are intentional distractors but still exposed so that
    # the action-space matches the full environment.
    get_inventory_facility_overview,
    get_debt_issuances_after_year,
)

###############################################################################
#                           Thin *tool* wrappers                              #
###############################################################################


@_make_tool
def list_all_obligation_categories_tool() -> List[str]:
    """Return every obligation category name present in the database."""

    return list_all_obligation_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal database identifier for the supplied *category*.

    Args:
        category_name: Obligation category name (case-insensitive).

    Returns:
        Primary-key id for the category.
    """

    return get_category_id(category_name)


@_make_tool
def get_total_for_category_id_tool(category_id: int) -> float:
    """Return the total undiscounted amount (in millions) for the category id.

    Args:
        category_id: Identifier obtained via ``get_category_id_tool``.

    Returns:
        Total contractual amount (USD millions).
    """

    return get_total_for_category_id(category_id)


@_make_tool
def get_payment_buckets_tool(category_name: str) -> Dict[str, float]:
    """Return a mapping of maturity buckets to amounts for the category.

    Args:
        category_name: Obligation category of interest.
    """

    return get_payment_buckets(category_name)


@_make_tool
def get_contractual_obligations_total_tool() -> float:
    """Return the aggregate *total contractual obligations* amount (millions)."""

    return get_contractual_obligations_total()

###############################################################################
#                     Supplemental / distractor wrappers                      #
###############################################################################


@_make_tool
def get_inventory_facility_overview_tool() -> List[Tuple[str, float, float]]:
    """Return (vendor, facility_limit, outstanding_balance) for each vendor."""

    return get_inventory_facility_overview()


@_make_tool
def get_debt_issuances_after_year_tool(year: int) -> List[Dict[str, Any]]:
    """Return debt issuances that mature strictly *after* the specified year.

    Args:
        year: Only issuances with maturity_year > year are returned.
    """

    return get_debt_issuances_after_year(year)


# ---------------------------------------------------------------------------
# Aggregate into the list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_obligation_categories_tool,
    get_category_id_tool,
    get_total_for_category_id_tool,
    get_payment_buckets_tool,
    get_contractual_obligations_total_tool,
    # Distractors
    get_inventory_facility_overview_tool,
    get_debt_issuances_after_year_tool,
]
