from __future__ import annotations

"""tool_proxy.py – bridges the raw helper functions living in
`tools_augmented.py` with Hugging-Face’s *smolagents* library.

Each function below is wrapped with the `@smolagents.tools.tool` decorator so
that the agent runner can discover them and call them at run-time.  The public
variable `TOOLS` is the list imported by `agent_runner.py`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_fiscal_year_id,
    get_income_statement_value,
    get_balance_sheet_value,
    list_income_statement_items,
    get_financial_ratio_value,
    compute_percentage,
)

###############################################################################
# Wrapper functions (decorated so that *smolagents* can auto-generate schemas)
###############################################################################


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:  # noqa: D401
    """Return the surrogate primary-key ID for a calendar *year*.

    Args:
        year: Calendar year to look up (e.g., ``2010``).

    Returns:
        Integer primary-key ID used inside the ``fiscal_year`` table.
    """
    return get_fiscal_year_id(year)


@_make_tool
def get_income_statement_value_tool(fiscal_year_id: int, line_item: str) -> float:  # noqa: D401,E501
    """Fetch a value (in millions of USD) from the *income_statement* table.

    Args:
        fiscal_year_id: Surrogate key obtained via ``get_fiscal_year_id_tool``.
        line_item: Exact name of the income-statement line item
            (case-insensitive), e.g. ``"Net Earnings (Loss)"``.

    Returns:
        Numeric amount expressed in **millions** of USD.
    """
    return get_income_statement_value(fiscal_year_id, line_item)


@_make_tool
def get_balance_sheet_value_tool(fiscal_year_id: int, line_item: str) -> float:  # noqa: D401,E501
    """Fetch a value (in millions of USD) from the *balance_sheet* table.

    Args:
        fiscal_year_id: Surrogate key for the fiscal year of interest.
        line_item: Exact balance-sheet line-item name, e.g. ``"Total Assets"``.

    Returns:
        Numeric amount expressed in **millions** of USD.
    """
    return get_balance_sheet_value(fiscal_year_id, line_item)


@_make_tool
def list_income_statement_items_tool(year: int) -> List[str]:  # type: ignore[override]
    """List all income-statement line items available for *year*.

    Args:
        year: Calendar year whose income-statement items should be returned.

    Returns:
        A list of line-item names present in the *income_statement* table for
        the specified year.
    """
    return list_income_statement_items(year)


@_make_tool
def get_financial_ratio_value_tool(fiscal_year_id: int, ratio_name: str) -> float:  # noqa: D401,E501
    """Return a pre-computed financial ratio (mostly a distraction tool).

    Args:
        fiscal_year_id: Surrogate key for the fiscal year.
        ratio_name: Name of the ratio (e.g., ``"Gross Margin"``).

    Returns:
        The ratio expressed as a percentage (float).
    """
    return get_financial_ratio_value(fiscal_year_id, ratio_name)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:  # noqa: D401,E501
    """Compute `(numerator / denominator) × 100` and round the result.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to round to (default ``1``).

    Returns:
        The computed percentage rounded to *decimals* decimal places.
    """
    return compute_percentage(numerator, denominator, decimals)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    get_fiscal_year_id_tool,
    get_income_statement_value_tool,
    get_balance_sheet_value_tool,
    list_income_statement_items_tool,
    get_financial_ratio_value_tool,
    compute_percentage_tool,
]
