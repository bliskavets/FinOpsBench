from __future__ import annotations

"""Proxy module that exposes the same callable tools defined in
`tools_augmented.py`, but wrapped with the `@_make_tool` decorator from
HuggingFace *smolagents* so that they can be consumed by the generic
`agent_runner.py` script.

Only JSON-serialisable arguments / return values are allowed.  We therefore
provide thin wrappers around each domain-specific helper, add precise
docstrings and register them as proper *smolagents* tools.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (the "real" logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_categories,
    get_commitment_amount_for_year_and_category,
    get_total_operating_lease_commitments,
    list_debt_securities,
    get_outstanding_amount_for_security,
)

# ---------------------------------------------------------------------------
#                              Tool Wrappers                                #
# ---------------------------------------------------------------------------


@_make_tool
def list_lease_categories_tool() -> List[str]:
    """Return the names of every lease-commitment category.

    Returns:
        List[str]: For example ``["Office", "Equipment", "Vehicles"]``.
    """

    return list_lease_categories()


@_make_tool
def get_commitment_amount_for_year_and_category_tool(year: str, category_name: str) -> float:
    """Return commitment amount (millions USD) for a given year & category.

    Args:
        year (str): Either a four-digit year such as "2017" or the literal
            string "thereafter".
        category_name (str): One of the names returned by
            ``list_lease_categories_tool``.

    Returns:
        float: Commitment amount expressed in millions of USD.
    """

    return get_commitment_amount_for_year_and_category(year, category_name)


@_make_tool
def get_total_operating_lease_commitments_tool() -> float:
    """Return the grand total of future minimum operating-lease commitments.

    Returns:
        float: Total commitments across all years & categories (millions USD).
    """

    return get_total_operating_lease_commitments()


# --------------------------- Distractor tools ------------------------------ #


@_make_tool
def list_debt_securities_tool() -> List[Dict]:
    """Return summary descriptors for each outstanding debt security.

    Returns:
        List[Dict]: Each dict contains keys ``security_id``, ``description``,
        ``coupon`` and ``maturity_year``.
    """

    return list_debt_securities()


@_make_tool
def get_outstanding_amount_for_security_tool(security_id: int) -> float:
    """Return the outstanding principal for a specified debt security.

    Args:
        security_id (int): Identifier obtained from
            ``list_debt_securities_tool``.

    Returns:
        float: Outstanding amount in millions of USD.
    """

    return get_outstanding_amount_for_security(security_id)


# ---------------------------------------------------------------------------
# Public tool list expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_lease_categories_tool,
    get_commitment_amount_for_year_and_category_tool,
    get_total_operating_lease_commitments_tool,
    list_debt_securities_tool,
    get_outstanding_amount_for_security_tool,
]

__all__ = ["TOOLS"]