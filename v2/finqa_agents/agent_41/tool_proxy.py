from __future__ import annotations

"""tool_proxy.py

Exposes the same high-level helpers defined in *tools_augmented.py* as
smolagents-compatible tools so that `agent_runner.py` can import and use them.

Every wrapper is decorated with `@_make_tool`, which turns the plain Python
function into a `smolagents.Tool` instance.  Each docstring follows Google
style so that *smolagents* can auto-generate JSON schemas for the arguments.
"""

from typing import List, Tuple, Dict, Any, Optional

from tools_augmented import (
    search_issuers,
    list_bonds_for_issuer,
    get_latest_term_version,
    get_coupon_rate_percent,
    get_payment_frequency,
    get_latest_principal_millions,
    compute_periodic_interest_payment,
    get_misc_cash_flows,
    list_all_bond_ids,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools required to solve the task
###############################################################################


@_make_tool
def search_issuers_tool(keyword: str) -> List[Tuple[int, str]]:
    """Return issuers whose *name* contains the given keyword (case-insensitive).

    Args:
        keyword: Sub-string to match inside issuer names.

    Returns:
        List of tuples ``(issuer_id, name)`` sorted alphabetically.
    """
    return search_issuers(keyword)


@_make_tool
def list_bonds_for_issuer_tool(issuer_id: int) -> List[Tuple[int, str]]:
    """List all bonds for the specified issuer.

    Args:
        issuer_id: Primary-key of the issuer.

    Returns:
        List of tuples ``(bond_id, bond_name)`` ordered by *bond_id*.
    """
    return list_bonds_for_issuer(issuer_id)


@_make_tool
def get_latest_term_version_tool(bond_id: int) -> int:
    """Fetch the highest version number recorded for a bond's terms.

    Args:
        bond_id: Bond primary-key.

    Returns:
        The maximum `version` integer found in the ``bond_terms`` table.
    """
    return get_latest_term_version(bond_id)


@_make_tool
def get_coupon_rate_percent_tool(bond_id: int, version: Optional[int] = None) -> float:
    """Retrieve the annual coupon rate (percentage) for a bond.

    Args:
        bond_id: Bond primary-key.
        version: Optional explicit version number.  If *None*, the most
            recent version is used automatically.

    Returns:
        Fixed coupon rate expressed as a percentage (e.g. 7.81).
    """
    return get_coupon_rate_percent(bond_id, version)


@_make_tool
def get_payment_frequency_tool(bond_id: int, version: Optional[int] = None) -> str:
    """Return the payment frequency string for a bond (e.g. ``"semi-annual"``).

    Args:
        bond_id: Bond primary-key.
        version: Optional version of the contractual terms.  Defaults to the
            latest version when omitted.

    Returns:
        Human-readable payment-frequency description.
    """
    return get_payment_frequency(bond_id, version)


@_make_tool
def get_latest_principal_millions_tool(bond_id: int) -> float:
    """Return the most recent principal outstanding for the bond.

    Args:
        bond_id: Bond primary-key.

    Returns:
        Principal outstanding expressed in millions of USD.
    """
    return get_latest_principal_millions(bond_id)


@_make_tool
def compute_periodic_interest_payment_tool(bond_id: int) -> float:
    """Compute coupon payment per period: *P × r / n*.

    Args:
        bond_id: Bond primary-key.

    Returns:
        Interest payment per coupon period (millions USD).
    """
    return compute_periodic_interest_payment(bond_id)

###############################################################################
# Additional "noise" tools – available but unnecessary for the optimal chain
###############################################################################


@_make_tool
def get_misc_cash_flows_tool(bond_id: int, limit: int = 3) -> List[Tuple[str, float, str]]:
    """Return an arbitrary subset of miscellaneous cash-flow rows (decoy).

    Args:
        bond_id: Bond primary-key.
        limit: Maximum number of rows to return.

    Returns:
        List of tuples ``(cf_date, amount_mil, description)``.
    """
    return get_misc_cash_flows(bond_id, limit)


@_make_tool
def list_all_bond_ids_tool() -> List[int]:
    """Return every bond_id present in the database (mostly noise).

    Args:
    Returns:
        List of all bond_id integers (unordered).
    """
    return list_all_bond_ids()

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    search_issuers_tool,
    list_bonds_for_issuer_tool,
    get_latest_term_version_tool,
    get_coupon_rate_percent_tool,
    get_payment_frequency_tool,
    get_latest_principal_millions_tool,
    compute_periodic_interest_payment_tool,
    # -- noise tools --------------------------------------------------------
    get_misc_cash_flows_tool,
    list_all_bond_ids_tool,
]
