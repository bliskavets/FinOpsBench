from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Proxy layer that exposes the *tools_augmented* helpers to **smolagents** via
`@_make_tool` wrappers.  The agent_runner.py script imports the variable
`TOOLS` from this module to obtain the callable tool objects it should pass to
`ToolCallingAgent`.

The wrappers add Google-style doc-strings so that **smolagents** can auto-
generate the JSON schema required for structured tool calling.  Other than the
metadata they simply forward the call to the underlying implementation.
"""

from typing import Any, Dict, List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific implementations (imported from the augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years,
    find_year_id,
    list_period_codes,
    get_period_id,
    get_share_purchase_record,
    get_price_for_year_period,
    compute_average,
    get_expected_volatility,
    get_pension_expense,
)

###############################################################################
# Core tool wrappers                                                           #
###############################################################################

@_make_tool
def list_years_tool() -> List[int]:
    """Return every calendar year present in the finance database.

    Returns:
        List[int]: Calendar years in ascending order.
    """
    return list_years()


@_make_tool
def find_year_id_tool(year: int) -> int:
    """Translate a calendar year (e.g. 2012) to its surrogate primary key.

    Args:
        year (int): Calendar year.

    Returns:
        int: Internal identifier used as foreign key in other tables.
    """
    return find_year_id(year)


@_make_tool
def list_period_codes_tool() -> List[Tuple[str, str]]:
    """List all purchase-period codes available in the database.

    Returns:
        List[Tuple[str, str]]: Tuples of ``(code, description)``.
    """
    return list_period_codes()


@_make_tool
def get_period_id_tool(code: str) -> int:
    """Return the surrogate key for a purchase-period code.

    Args:
        code (str): Period code, e.g. "H1" or "H2".

    Returns:
        int: Primary-key in the ``purchase_periods`` table.
    """
    return get_period_id(code)


@_make_tool
def get_share_purchase_record_tool(year_id: int, period_id: int) -> Dict[str, Any]:
    """Retrieve the full share-purchase record for a (year, period) pair.

    Args:
        year_id (int): Surrogate key from ``years`` table.
        period_id (int): Surrogate key from ``purchase_periods`` table.

    Returns:
        Dict[str, Any]: Keys include ``id, year_id, period_id, price, volume_mn, source``.
    """
    return get_share_purchase_record(year_id, period_id)


@_make_tool
def get_price_for_year_period_tool(year_id: int, period_id: int) -> float:
    """Convenience wrapper that returns only the price for a (year, period).

    Args:
        year_id (int): Year key.
        period_id (int): Period key.

    Returns:
        float: Purchase price in USD per share.
    """
    return get_price_for_year_period(year_id, period_id)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of the supplied numeric values.

    Args:
        values (List[float]): Non-empty list of numbers.

    Returns:
        float: Arithmetic mean.
    """
    return compute_average(values)

###############################################################################
# Decoy / distraction tool wrappers                                            #
###############################################################################

@_make_tool
def get_expected_volatility_tool(year: int) -> float:
    """Return the expected stock-price volatility for *year* (decoy).

    Args:
        year (int): Calendar year.

    Returns:
        float: Volatility percentage (synthetic).
    """
    return get_expected_volatility(year)


@_make_tool
def get_pension_expense_tool(year: int) -> float:
    """Return the company's pension expense for *year* (decoy).

    Args:
        year (int): Calendar year.

    Returns:
        float: Expense in millions of USD (synthetic).
    """
    return get_pension_expense(year)

# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools
    list_years_tool,
    find_year_id_tool,
    list_period_codes_tool,
    get_period_id_tool,
    get_share_purchase_record_tool,
    get_price_for_year_period_tool,
    compute_average_tool,
    # Decoys – included to mirror *tools_augmented* interface
    get_expected_volatility_tool,
    get_pension_expense_tool,
]