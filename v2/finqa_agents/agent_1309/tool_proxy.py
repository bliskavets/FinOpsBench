from __future__ import annotations
"""tool_proxy.py

A light-weight proxy that exposes the helper functions found in
`tools_augmented.py` as *smolagents* tools so that they can be used by the
LLM agent defined in ``agent_runner.py``.

Key points
-----------
1. We **re-build** the SQLite database at import-time to guarantee the expected
   schema is present before any tool call is executed.  The operation is
   idempotent and inexpensive for the tiny synthetic dataset.
2. Every wrapped function features a Google-style docstring because
   *smolagents* validates the docstring during tool registration.
3. The list ``TOOLS`` is what `agent_runner.py` imports and passes to
   `ToolCallingAgent`.
"""

from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# 1️⃣  Make sure the synthetic DB exists (safe to re-create each time)
# ---------------------------------------------------------------------------
import synthetic_db_generator_augmented as _db_gen  # noqa: E402,F401

_db_gen.main("synthetic_finance.db")

# ---------------------------------------------------------------------------
# 2️⃣  Domain helpers (actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_all_companies,
    find_company_id,
    list_ipos_for_company,
    list_usage_events_for_ipo,
    get_usage_amount_billions,
    get_net_proceeds_for_ipo,
    search_usage_events,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# 3️⃣  smolagents decorator
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# Wrapper tools                                                               #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[Dict[str, Any]]:
    """Return identifiers and names of every company in the dataset.

    Returns:
        List[Dict[str, Any]]: Each dict has keys ``company_id`` (int) and
            ``name`` (str).
    """
    return list_all_companies()


@_make_tool
def find_company_id_tool(name_substring: str) -> Optional[int]:
    """Return the *company_id* whose name contains ``name_substring`` (case-insensitive).

    Args:
        name_substring (str): Substring to search for in company names
            (e.g. ``"visa"``).

    Returns:
        Optional[int]: Numeric identifier of the first alphabetical match, or
            ``None`` if nothing matches.
    """
    return find_company_id(name_substring)


@_make_tool
def list_ipos_for_company_tool(company_id: int) -> List[Dict[str, Any]]:
    """List IPO records that belong to the specified company.

    Args:
        company_id (int): Identifier retrieved from ``list_all_companies`` or
            ``find_company_id``.

    Returns:
        List[Dict[str, Any]]: Each dict includes ``ipo_id`` (int), ``ipo_date``
            (str, ISO), and ``net_proceeds_billions`` (float).
    """
    return list_ipos_for_company(company_id)


@_make_tool
def list_usage_events_for_ipo_tool(ipo_id: int) -> List[Dict[str, Any]]:
    """Enumerate proceeds-usage events for a given IPO.

    Args:
        ipo_id (int): IPO identifier obtained from ``list_ipos_for_company``.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``usage_id`` (int) and
            ``description`` (str).
    """
    return list_usage_events_for_ipo(ipo_id)


@_make_tool
def get_usage_amount_billions_tool(usage_id: int) -> float:
    """Return the monetary amount (in *billions USD*) of the usage event.

    Args:
        usage_id (int): Identifier taken from ``list_usage_events_for_ipo``.

    Returns:
        float: Amount in billions of USD (out-flows are negative).
    """
    return get_usage_amount_billions(usage_id)


@_make_tool
def get_net_proceeds_for_ipo_tool(ipo_id: int) -> float:
    """Return total net proceeds (in billions USD) for the specified IPO.

    Args:
        ipo_id (int): IPO identifier.

    Returns:
        float: Net proceeds in billions of USD.
    """
    return get_net_proceeds_for_ipo(ipo_id)


@_make_tool
def search_usage_events_tool(company_id: int, keyword: str) -> List[int]:
    """Search usage events whose description contains ``keyword``.

    Args:
        company_id (int): Company identifier.
        keyword (str): Case-insensitive substring to search for (e.g.
            ``"escrow"``).

    Returns:
        List[int]: List of ``usage_id`` values whose description matched.
    """
    return search_usage_events(company_id, keyword)


@_make_tool
def compute_percentage_tool(part: float, total: float, absolute_value: bool = True) -> str:
    """Compute ``part / total × 100`` and format as percentage string.

    Args:
        part (float): Numerator value.
        total (float): Denominator value.
        absolute_value (bool, optional): Whether to apply ``abs(part)`` before
            division.  Defaults to ``True`` because cash out-flows are stored as
            negative numbers.

    Returns:
        str: Formatted percentage with one-decimal precision, e.g. ``"15.7%"``.
    """
    return compute_percentage(part, total, absolute_value)

###############################################################################
# Public export – what agent_runner.py expects                               #
###############################################################################

TOOLS = [
    list_all_companies_tool,
    find_company_id_tool,
    list_ipos_for_company_tool,
    list_usage_events_for_ipo_tool,
    get_usage_amount_billions_tool,
    get_net_proceeds_for_ipo_tool,
    search_usage_events_tool,
    compute_percentage_tool,
]
