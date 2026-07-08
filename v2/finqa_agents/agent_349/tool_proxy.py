from __future__ import annotations

"""
`tool_proxy.py`
================
This module re-exports the helper functions in `tools_augmented.py` but wraps
(each of) them with the `@tool` decorator that HuggingFace *smolagents*
expects.  The wrappers add **no business logic**—they simply forward the call—
but they do provide richly-annotated docstrings so that *smolagents* can build
valid JSON schemas for tool invocation.
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Concrete implementations (the "real" work lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_oci_items_before_tax,
    get_federal_tax_rate,
    get_state_tax_rate,
    calculate_net_after_tax,
    list_available_oci_years,
    get_disclosure_footnote,
)

###############################################################################
# 1) OCI-RELATED TOOL
###############################################################################

@_make_tool
def list_oci_items_before_tax_tool(
    year: int,
    only_equity_affecting: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    """Return OCI line-items for *year* (**before-tax** figures only).

    Args:
        year: Fiscal year to query (e.g. ``2001``).
        only_equity_affecting: Behaviour selector –
            • ``True``  → include *only* rows that remain in equity at year-end.
            • ``False`` → include rows that do **not** remain in equity.
            • ``None``  → include **all** rows (default).

    Returns:
        A list where each element is a dict with keys:
        ``description``, ``amount_before_tax``, ``remains_in_equity``,
        ``entry_type``.
    """
    return list_oci_items_before_tax(year, only_equity_affecting=only_equity_affecting)

###############################################################################
# 2) TAX-RATE TOOLS
###############################################################################

@_make_tool
def get_federal_tax_rate_tool(year: int) -> float:
    """Return the *federal* statutory income-tax rate for *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2001``).
    Returns:
        The federal tax rate expressed in decimal form (e.g. ``0.35`` for 35 %).
    """
    return get_federal_tax_rate(year)


@_make_tool
def get_state_tax_rate_tool(year: int) -> float:
    """Return the *state* statutory income-tax rate for *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2001``).
    Returns:
        The state tax rate expressed in decimal form (e.g. ``0.15`` for 15 %).
    """
    return get_state_tax_rate(year)


@_make_tool
def calculate_net_after_tax_tool(
    before_tax_amount: int,
    federal_rate: float,
    state_rate: float,
) -> int:
    """Convert a before-tax OCI amount to its **net-of-tax** equivalent.

    Args:
        before_tax_amount: OCI amount before tax (*millions* of USD).
        federal_rate: Federal statutory tax rate (decimal).
        state_rate: State statutory tax rate (decimal).

    Returns:
        The net-of-tax OCI amount, rounded to the nearest whole million.
    """
    return calculate_net_after_tax(before_tax_amount, federal_rate, state_rate)

###############################################################################
# 3) SUPPLEMENTARY / DISTRACTION TOOLS
###############################################################################

@_make_tool
def list_available_oci_years_tool() -> List[int]:
    """List all fiscal years for which OCI data exist.

    Returns:
        A list of years (integers) sorted in ascending order.
    """
    return list_available_oci_years()


@_make_tool
def get_disclosure_footnote_tool(footnote_id: int) -> str:
    """Retrieve the text of a disclosure footnote (mostly background).

    Args:
        footnote_id: Numeric identifier of the footnote.
    Returns:
        The footnote’s text.
    """
    return get_disclosure_footnote(footnote_id)

###############################################################################
# Registry consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_oci_items_before_tax_tool,
    get_federal_tax_rate_tool,
    get_state_tax_rate_tool,
    calculate_net_after_tax_tool,
    list_available_oci_years_tool,
    get_disclosure_footnote_tool,
]
