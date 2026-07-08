from __future__ import annotations

"""tool_proxy.py – wrappers that expose the helpers in *tools_augmented.py*
so they can be consumed by HuggingFace's *smolagents* runtime.

Each public function in tools_augmented.py that might be useful for the agent
is wrapped with the @_make_tool decorator to auto-generate an OpenAI-compatible
JSON schema.  The wrapped callables are collected into the TOOLS list that
agent_runner.py imports.
"""

from typing import Any, Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (actual logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id,
    list_all_settlement_codes,
    get_settlement_basic_info,
    find_settlements_between_companies,
    list_element_types,
    get_element_amount_million,
    get_full_monetary_breakdown,
    compute_total_amount_million,
    get_royalty_periods,
    calculate_percentage,
)

###############################################################################
# Tool wrappers – one thin wrapper per public helper                          #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return the names of every company stored in the database (sorted).

    Args:
        None
    Returns:
        A list of company names in alphabetical order.
    """
    return list_all_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Resolve a company name to its internal numeric identifier.

    Args:
        company_name: Exact (case-insensitive) company name.

    Returns:
        Integer primary-key id if the company exists, else **None**.
    """
    return get_company_id(company_name)


@_make_tool
def list_all_settlement_codes_tool() -> List[str]:
    """List every short settlement *code* in the system.

    Args:
        None
    Returns:
        Alphabetically sorted list of settlement codes.
    """
    return list_all_settlement_codes()


@_make_tool
def get_settlement_basic_info_tool(code: str) -> Optional[Dict[str, Any]]:
    """Fetch basic metadata (id, description, date) for a settlement.

    Args:
        code: Settlement code obtained via list_all_settlement_codes_tool().
    Returns:
        Dict with keys ``id``, ``description``, ``date`` or **None** if the
        code is not found.
    """
    return get_settlement_basic_info(code)


@_make_tool
def find_settlements_between_companies_tool(company1: str, company2: str) -> List[str]:
    """Find settlements that involve *both* specified companies.

    Args:
        company1: First company name.
        company2: Second company name.
    Returns:
        List of settlement codes where the two companies appear as parties.
    """
    return find_settlements_between_companies(company1, company2)


@_make_tool
def list_element_types_tool() -> List[str]:
    """Return all supported monetary element type names (e.g., license agreement).

    Args:
        None
    Returns:
        Alphabetically sorted list of element type names.
    """
    return list_element_types()


@_make_tool
def get_element_amount_million_tool(settlement_id: int, element_type_name: str) -> float:
    """Retrieve the amount (in millions of USD) assigned to a settlement element.

    Args:
        settlement_id: Internal settlement id.
        element_type_name: Element name (case-insensitive).
    Returns:
        Amount expressed in millions of U.S. dollars.
    """
    return get_element_amount_million(settlement_id, element_type_name)


@_make_tool
def get_full_monetary_breakdown_tool(settlement_id: int) -> Dict[str, float]:
    """Return a full mapping of {element_name: amount_in_millions} for a settlement.

    Args:
        settlement_id: Internal settlement id.
    Returns:
        Dictionary mapping element names to their amounts.
    """
    return get_full_monetary_breakdown(settlement_id)


@_make_tool
def compute_total_amount_million_tool(settlement_id: int) -> float:
    """Compute the total monetary amount (in millions) for a settlement.

    Args:
        settlement_id: Internal settlement id.
    Returns:
        Sum of all monetary elements (USD millions).
    """
    return compute_total_amount_million(settlement_id)


@_make_tool
def get_royalty_periods_tool(settlement_id: int, limit: int = 5) -> List[Tuple[str, str, float, float]]:
    """Return up to *limit* royalty periods for a settlement (noise tool).

    Args:
        settlement_id: Internal settlement id.
        limit: Maximum number of periods to return (default 5).
    Returns:
        List of tuples (period_start, period_end, min_payment_mm, max_payment_mm).
    """
    return get_royalty_periods(settlement_id, limit)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 0) -> str:
    """Express *part/whole* as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        decimals: Number of decimal places (default **0**).
    Returns:
        Percentage formatted as a string, e.g., "22%" or "22.5%".
    """
    return calculate_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_companies_tool,
    get_company_id_tool,
    list_all_settlement_codes_tool,
    get_settlement_basic_info_tool,
    find_settlements_between_companies_tool,
    list_element_types_tool,
    get_element_amount_million_tool,
    get_full_monetary_breakdown_tool,
    compute_total_amount_million_tool,
    get_royalty_periods_tool,
    calculate_percentage_tool,
]
