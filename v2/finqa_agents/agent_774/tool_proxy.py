from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the exact same callable surface as *tools_augmented.py*,
wrapped with the `@tool` decorator provided by the *smolagents* library so that
`agent_runner.py` can import a ready-made `TOOLS` list.

Only lightweight glue code is added – no business logic is re-implemented here;
all computation continues to live inside *tools_augmented.py*.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-exported domain functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_ending_unrecognized_tax_benefit_balance,
    get_beginning_unrecognized_tax_benefit_balance,
    get_unrecognized_tax_benefit_movements,
    get_total_unrecognized_tax_benefit_movements,
    list_fiscal_years_with_balance_data,
    get_stock_repurchases_summary,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################

@_make_tool
def get_ending_unrecognized_tax_benefit_balance_tool(fiscal_year: int) -> int:
    """Return the year-end balance (in thousands of USD) of unrecognised tax
    benefits for *fiscal_year*.

    Args:
        fiscal_year: Fiscal year whose closing balance is requested (e.g., 2007).
    Returns:
        Year-end balance expressed in thousands of dollars.
    """

    return get_ending_unrecognized_tax_benefit_balance(fiscal_year)


@_make_tool
def get_beginning_unrecognized_tax_benefit_balance_tool(fiscal_year: int) -> int:
    """Return the beginning balance (in thousands of USD) for *fiscal_year*.

    Internally, this equals the prior year’s closing balance.

    Args:
        fiscal_year: Fiscal year whose opening balance is desired.
    Returns:
        Beginning balance expressed in thousands of dollars.
    """

    return get_beginning_unrecognized_tax_benefit_balance(fiscal_year)


@_make_tool
def get_unrecognized_tax_benefit_movements_tool(fiscal_year: int) -> List[Dict]:
    """Return all individual movement line-items that affected the balance in
    *fiscal_year*.

    Args:
        fiscal_year: Fiscal year for which movement detail is required.
    Returns:
        A list of dicts, each containing ``description`` and ``amount`` keys.
    """

    return get_unrecognized_tax_benefit_movements(fiscal_year)


@_make_tool
def get_total_unrecognized_tax_benefit_movements_tool(fiscal_year: int) -> int:
    """Return the net sum (in thousands of USD) of all movement amounts for
    *fiscal_year*.

    Args:
        fiscal_year: Fiscal year whose net movements are requested.
    Returns:
        Signed total of all movement amounts (thousands of dollars).
    """

    return get_total_unrecognized_tax_benefit_movements(fiscal_year)


# ---------------------------  Distraction tools  ---------------------------

@_make_tool
def list_fiscal_years_with_balance_data_tool() -> List[int]:
    """Return every fiscal year for which any year-end balance exists.

    Returns:
        Ordered list of fiscal years available in the database.
    """

    return list_fiscal_years_with_balance_data()


@_make_tool
def get_stock_repurchases_summary_tool(year: int) -> Dict:
    """Return total shares repurchased and aggregate cost for *year* (millions).

    This information is unrelated to unrecognised tax benefits and is included
    mainly as a decoy.

    Args:
        year: Calendar year to summarise (e.g., 2007).
    Returns:
        Dict with keys ``shares`` (int) and ``cost_millions`` (float).
    """

    return get_stock_repurchases_summary(year)

###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    get_ending_unrecognized_tax_benefit_balance_tool,
    get_beginning_unrecognized_tax_benefit_balance_tool,
    get_unrecognized_tax_benefit_movements_tool,
    get_total_unrecognized_tax_benefit_movements_tool,
    list_fiscal_years_with_balance_data_tool,
    get_stock_repurchases_summary_tool,
]
