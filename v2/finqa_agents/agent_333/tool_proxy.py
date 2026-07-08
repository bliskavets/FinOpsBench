from __future__ import annotations

"""Proxy layer that exposes the helper functions in *tools_augmented.py* to the
HuggingFace **smolagents** runtime used by *agent_runner.py*.

Every wrapped function below is decorated with `@_make_tool`, which converts
the plain Python callable into a `Tool` object consumable by
`ToolCallingAgent`.  The public list `TOOLS` contains exactly the same logical
capabilities that exist in *tools_augmented.py* while hiding all SQL details
from the LLM.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
# Import the underlying helpers that actually query the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_categories,
    list_lease_periods,
    get_commitment_amount,
    list_commitments_for_category,
    get_total_commitments_for_category,
    get_total_derivative_exposure,
    get_largest_guarantee_max_obligation,
)

# `smolagents.tools.tool` is the decorator that turns a callable into a Tool
from smolagents.tools import tool as _make_tool

###############################################################################
# Lease-related tools – required for the correct solution                     #
###############################################################################


@_make_tool
def list_lease_categories_tool() -> List[str]:
    """Return all lease-commitment categories present in the database."""

    return list_lease_categories()


@_make_tool
def list_lease_periods_tool() -> List[str]:
    """Return the textual labels of all lease periods (e.g. "2017", "thereafter")."""

    return list_lease_periods()


@_make_tool
def get_commitment_amount_tool(category_name: str, period_label: str) -> float:
    """Return the commitment amount (USD millions) for *category* in *period*.

    Args:
        category_name: Exact lease-category name as returned by
            `list_lease_categories_tool` (e.g. "operating").
        period_label: Period label as returned by `list_lease_periods_tool`
            (e.g. "2017" or "thereafter").

    Returns:
        Commitment amount expressed in millions of U.S. dollars.
    """

    return get_commitment_amount(category_name, period_label)


@_make_tool
def list_commitments_for_category_tool(category_name: str) -> List[Tuple[str, float]]:
    """Return a list of (period_label, amount) tuples for the given category.

    Args:
        category_name: Lease-category name whose period-by-period commitments
            are requested.  Must exactly match one of the strings returned by
            `list_lease_categories_tool`.

    Returns:
        A list of tuples where each tuple contains:
            • period_label (str)
            • commitment amount in millions of U.S. dollars (float)
    """

    return list_commitments_for_category(category_name)


@_make_tool
def get_total_commitments_for_category_tool(category_name: str) -> float:
    """Return the total future minimum lease commitments for a category.

    Args:
        category_name: Lease-category name as returned by
            `list_lease_categories_tool`.

    Returns:
        Sum of all period amounts for the specified category (USD millions).
    """

    return get_total_commitments_for_category(category_name)

###############################################################################
# Supplementary / distraction tools – not required for the optimal answer    #
###############################################################################


@_make_tool
def get_total_derivative_exposure_tool() -> float:
    """Return the aggregate net market exposure of all derivative contracts."""

    return get_total_derivative_exposure()


@_make_tool
def get_largest_guarantee_max_obligation_tool() -> Tuple[int, float]:
    """Return `(guarantee_id, max_obligation)` for the single largest guarantee."""

    return get_largest_guarantee_max_obligation()

###############################################################################
# Public list consumed by *agent_runner.py*                                  #
###############################################################################

TOOLS = [
    list_lease_categories_tool,
    list_lease_periods_tool,
    get_commitment_amount_tool,
    list_commitments_for_category_tool,
    get_total_commitments_for_category_tool,
    # Distraction tools – kept to mirror full tool surface
    get_total_derivative_exposure_tool,
    get_largest_guarantee_max_obligation_tool,
]
