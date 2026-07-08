from __future__ import annotations

"""tool_proxy.py – bridges *tools_augmented.py* with HuggingFace smolagents.

This file exposes a list named ``TOOLS`` that the evaluation harness (see
agent_runner.py) imports.  Each element of ``TOOLS`` is a *smolagents*‐compatible
wrapper around a domain helper located in ``tools_augmented.py``.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Low-level helper functions (actual business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    list_share_classes,
    list_dividend_declarations_for_share_class,
    get_dividend_details,
    get_registered_holder_snapshot,
    list_insider_transactions,
    get_average_dividend_in_year,
)

# ---------------------------------------------------------------------------
# 1️⃣  Thin wrappers so that smolagents can introspect arguments & docstrings
# ---------------------------------------------------------------------------


@_make_tool
def search_companies_tool(keyword: str) -> List[Dict[str, Any]]:  # noqa: D401,E501
    """Return companies whose legal name contains *keyword* (case-insensitive).

    Args:
        keyword: Substring to match against ``legal_name``.
    Returns:
        A list of dicts with keys ``id, ticker, legal_name, sector, country``.
    """
    return search_companies(keyword)


@_make_tool
def list_share_classes_tool(company_id: int) -> List[Dict[str, Any]]:  # noqa: D401,E501
    """List all share classes issued by *company_id*.

    Args:
        company_id: Primary-key id of the company.
    Returns:
        List of dicts with keys ``id, class_symbol, description, total_outstanding``.
    """
    return list_share_classes(company_id)


@_make_tool
def list_dividend_declarations_for_share_class_tool(  # noqa: D401,E501
    share_class_id: int, year: int
) -> List[Dict[str, Any]]:
    """Return dividend declarations for a share class in a calendar year.

    Args:
        share_class_id: Identifier of the share class (e.g. common stock).
        year: Four-digit year (e.g. 2019).
    Returns:
        List of dicts with keys ``id`` and ``declaration_date`` sorted chronologically.
    """
    return list_dividend_declarations_for_share_class(share_class_id, year)


@_make_tool
def get_dividend_details_tool(dividend_id: int) -> Dict[str, Any]:  # noqa: D401,E501
    """Detailed information about a specific dividend record.

    Args:
        dividend_id: Primary-key id of the dividend.
    Returns:
        Dict with keys ``share_class_id, declaration_date, payable_date,``
        ``dividend_per_share, currency``.  Returns an empty dict when the record
        cannot be found.
    """
    details = get_dividend_details(dividend_id)
    return {} if details is None else details


@_make_tool
def get_registered_holder_snapshot_tool(  # noqa: D401,E501
    share_class_id: int, reference_date: str
) -> int:
    """Number of registered holders on or immediately before *reference_date*.

    Args:
        share_class_id: Share class identifier.
        reference_date: ISO date string (YYYY-MM-DD).
    Returns:
        Integer holder count, or ``-1`` when no snapshot exists.
    """
    holders = get_registered_holder_snapshot(share_class_id, reference_date)
    return -1 if holders is None else holders


# ------------------------- Optional / distractor tools ---------------------

@_make_tool
def list_insider_transactions_tool(  # noqa: D401,E501
    company_id: int, start_date: str, end_date: str
) -> List[Dict[str, Any]]:
    """Return insider transactions between *start_date* and *end_date*.

    Args:
        company_id: Company id.
        start_date: ISO start date (inclusive).
        end_date: ISO end date (inclusive).
    Returns:
        Chronologically sorted list of insider trades.
    """
    return list_insider_transactions(company_id, start_date, end_date)


@_make_tool
def get_average_dividend_in_year_tool(company_id: int, year: int) -> float:  # noqa: D401,E501
    """Average dividend per share declared by *company_id* in *year*.

    Args:
        company_id: Company id.
        year: Four-digit year.
    Returns:
        Floating-point average dividend; returns ``float('nan')`` if no data.
    """
    avg = get_average_dividend_in_year(company_id, year)
    return float("nan") if avg is None else avg


# ---------------------------------------------------------------------------
# 2️⃣  Aggregate into the list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    search_companies_tool,
    list_share_classes_tool,
    list_dividend_declarations_for_share_class_tool,
    get_dividend_details_tool,
    get_registered_holder_snapshot_tool,
    list_insider_transactions_tool,
    get_average_dividend_in_year_tool,
]
