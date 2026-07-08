from __future__ import annotations

"""Proxy module that exposes every domain-specific helper function contained in
*tools_augmented.py* as a smolagents-compatible *Tool* object.

The only purpose of this file is to adapt the already-implemented helpers so
that they can be discovered and invoked by **HuggingFace smolagents**.  Each
public function below is a very thin wrapper around its counterpart in
*tools_augmented.py* and is decorated with `@_make_tool`, which converts the
plain Python callable into the *Tool* dataclass expected by the agent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_periods_for_company,
    list_asset_categories,
    get_investment_amount,
    compute_total_investments,
    list_audit_adjustments,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Wrapper functions (all docstrings MUST document parameters for smolagents)
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies recorded in the finance database.

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def list_periods_for_company_tool(company_name: str) -> List[str]:
    """Return every unique *period_label* stored for the specified company.

    Args:
        company_name: Exact name of the company (case-insensitive).

    Returns:
        A list of period labels sorted alphabetically.
    """

    return list_periods_for_company(company_name)


@_make_tool
def list_asset_categories_tool() -> List[str]:
    """Return the complete set of asset-category labels available.

    Returns:
        A list of asset-category labels sorted alphabetically.
    """

    return list_asset_categories()


@_make_tool
def get_investment_amount_tool(
    company_name: str,
    period_label: str,
    category_label: str,
) -> int:
    """Return the amount (thousands USD) for *(company, period, category)*.

    Args:
        company_name: Name of the company (case insensitive).
        period_label: Reporting or transaction period (exact label as stored).
        category_label: Asset-category label (case insensitive).

    Returns:
        Integer amount expressed in thousands of USD.
    """

    return get_investment_amount(company_name, period_label, category_label)


@_make_tool
def compute_total_investments_tool(company_name: str, period_label: str) -> int:
    """Return the *total real estate investments* figure for the tuple.

    Args:
        company_name: Company name.
        period_label: Reporting / transaction period label.

    Returns:
        Integer amount (thousands USD) recorded under the total category.
    """

    return compute_total_investments(company_name, period_label)


@_make_tool
def list_audit_adjustments_tool(company_name: str, period_label: str) -> List[int]:
    """Return the audit-trail adjustment amounts for investments in the period.

    NOTE – These adjustments are *irrelevant* to the primary analytical task
    but are exposed to mirror the full domain toolbox.

    Args:
        company_name: Name of the company.
        period_label: Reporting / transaction period.

    Returns:
        A list of adjustment integers (may be empty).
    """

    return list_audit_adjustments(company_name, period_label)


@_make_tool
def format_percentage_tool(numerator: int, denominator: int, decimal_places: int = 1) -> str:
    """Format *numerator / denominator* as a percentage string.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
        decimal_places: Number of decimal places to include (default: 1).

    Returns:
        Percentage string such as "96.4%".
    """

    return format_percentage(numerator, denominator, decimal_places)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    list_periods_for_company_tool,
    list_asset_categories_tool,
    get_investment_amount_tool,
    compute_total_investments_tool,
    list_audit_adjustments_tool,
    format_percentage_tool,
]
