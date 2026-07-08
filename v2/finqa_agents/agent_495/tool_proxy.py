from __future__ import annotations

"""tool_proxy.py

Expose domain-specific helper functions from *tools_augmented.py* as
`smolagents` Tool objects.  The @_make_tool decorator relies on well-formed
Google-style docstrings to auto-generate a JSON schema, therefore every
argument appearing in the signature **must** be documented below.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    calculate_number_of_stockholders,
    get_company_id,
    get_declaration_ids,
    get_payment_info,
    get_per_share_from_declaration,
    list_recent_record_dates,
)


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal company identifier.

    Args:
        company_name: Exact legal name as stored in the database, e.g.
            "Humana Inc.".

    Returns:
        The integer primary-key of the company or ``None`` when the name is
        absent.
    """

    return get_company_id(company_name)


@_make_tool
def get_declaration_ids_tool(company_id: int, record_date: str) -> List[int]:
    """List dividend declaration IDs that satisfy both filters.

    Args:
        company_id: Identifier obtained via `get_company_id_tool`.
        record_date: Stock-holder record date in ISO-8601 format
            (``YYYY-MM-DD``).

    Returns:
        A list of integer declaration IDs (possibly empty).
    """

    return get_declaration_ids(company_id, record_date)


@_make_tool
def get_per_share_from_declaration_tool(declaration_id: int) -> Optional[float]:
    """Return the dividend per-share amount for a declaration.

    Args:
        declaration_id: Value produced by `get_declaration_ids_tool`.

    Returns:
        Dividend per share in US-dollars, or ``None`` if the ID is invalid.
    """

    return get_per_share_from_declaration(declaration_id)


@_make_tool
def get_payment_info_tool(declaration_id: int) -> Optional[Dict[str, Any]]:
    """Return payment information associated with a declaration.

    Args:
        declaration_id: Value produced by `get_declaration_ids_tool`.

    Returns:
        ``{"payment_date": str, "aggregate_million": float}`` or ``None`` if
        no matching payment exists.
    """

    return get_payment_info(declaration_id)


@_make_tool
def calculate_number_of_stockholders_tool(per_share_usd: float, aggregate_million_usd: float) -> int:
    """Convert monetary figures into the number of shares (millions).

    Args:
        per_share_usd: Dividend declared per common share (USD).
        aggregate_million_usd: Aggregate dividend amount (millions of USD).

    Returns:
        Number of shares outstanding, rounded to the nearest million (int).
    """

    return calculate_number_of_stockholders(per_share_usd, aggregate_million_usd)


@_make_tool
def list_recent_record_dates_tool(company_id: int, limit: int = 10) -> List[str]:
    """Return recent record dates for a company.

    Args:
        company_id: Internal identifier of the company.
        limit: Maximum number of dates to return (default 10).

    Returns:
        A list of ISO-8601 date strings ordered descending.
    """

    return list_recent_record_dates(company_id, limit)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id_tool,
    get_declaration_ids_tool,
    get_per_share_from_declaration_tool,
    get_payment_info_tool,
    calculate_number_of_stockholders_tool,
    list_recent_record_dates_tool,
]
