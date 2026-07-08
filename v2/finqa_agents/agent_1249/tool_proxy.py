from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the high-level helpers implemented in ``tools_augmented.py`` as
*smolagents*-compatible tools.  The module is imported by ``agent_runner.py``
which expects a single public variable – ``TOOLS`` – containing the wrapped
callables.

Each docstring follows the convention required by *smolagents*: every input
argument appears under an *Args* section and the returned value under a
*Returns* section.  This enables the library to auto-generate JSON schemas for
function calls.
"""

from typing import Any, Dict, List

from tools_augmented import (
    calculate_ratio,
    get_company_financial_amount,
    get_primary_company_name,
    get_random_macro_indicator,
    get_total_assets,
    list_all_companies,
    list_financial_item_names,
)

# ---------------------------------------------------------------------------
# Optional import guard – allows static analysis / offline execution without
# the *smolagents* package while still providing the same runtime interface.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – smolagents expected at runtime

    def _make_tool(fn):  # type: ignore
        """No-op decorator used when *smolagents* is unavailable."""

        return fn


# ---------------------------------------------------------------------------
# Core tools (required for the optimal reasoning path)
# ---------------------------------------------------------------------------

@_make_tool
def get_primary_company_name_tool() -> str:
    """Return the name of the company flagged as the primary reporting entity.

    Args:
        None
    Returns:
        The *exact* company name set in the database with the *is_primary*
        flag.
    """

    return get_primary_company_name()


@_make_tool
def list_financial_item_names_tool(company_name: str) -> List[str]:
    """List every financial-statement line item recorded for a company.

    Args:
        company_name: Exact name of the company whose line items should be
            retrieved.
    Returns:
        An alphabetically sorted list of financial-statement line-item names.
    """

    return list_financial_item_names(company_name)


@_make_tool
def get_company_financial_amount_tool(company_name: str, item_name: str, year: int) -> int:
    """Return the reported amount (in thousands USD) for a specific item.

    Args:
        company_name: Name of the company (must exactly match the database
            entry).
        item_name: Financial-statement line item (e.g., "Reinsurance & Premium Receivables").
        year: Fiscal year expressed as four digits (e.g., 2014).
    Returns:
        The amount stored in the database, expressed in *thousands* of U.S.
        dollars.
    """

    return get_company_financial_amount(company_name, item_name, year)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute *numerator ÷ denominator* rounded to two decimal places.

    Args:
        numerator: The dividend in the ratio calculation.
        denominator: The divisor in the ratio calculation.  Must not be zero.
    Returns:
        The ratio rounded to two decimal places.
    """

    return calculate_ratio(numerator, denominator)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – exposed for realism but not essential
# ---------------------------------------------------------------------------

@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return a sorted list with the names of *all* companies in the database.

    Args:
        None
    Returns:
        List of company names (alphabetically sorted).
    """

    return list_all_companies()


@_make_tool
def get_random_macro_indicator_tool(year: int) -> Dict[str, Any]:
    """Provide synthetic macro-economic indicators (pure noise).

    Args:
        year: Calendar year for which fake indicators should be generated.
    Returns:
        Dictionary containing deterministic yet synthetic macro-economic data
        such as GDP growth, CPI, unemployment, etc.
    """

    return get_random_macro_indicator(year)


@_make_tool
def get_total_assets_tool(company_name: str, year: int) -> int:
    """Return *Total Assets* for a company and year (decoy information).

    Args:
        company_name: Name of the company.
        year: Fiscal year (four-digit).
    Returns:
        Total assets expressed in thousands of U.S. dollars.
    """

    return get_total_assets(company_name, year)


# ---------------------------------------------------------------------------
# Public list of wrapped tools – imported by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    get_primary_company_name_tool,
    list_financial_item_names_tool,
    get_company_financial_amount_tool,
    calculate_ratio_tool,
    # Distractors
    list_all_companies_tool,
    get_random_macro_indicator_tool,
    get_total_assets_tool,
]