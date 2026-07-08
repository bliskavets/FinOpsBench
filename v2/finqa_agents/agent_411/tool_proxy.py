from __future__ import annotations

"""Smolagents-compatible wrappers around the *augmented* finance tool-kit.

Each function from `tools_augmented.py` is wrapped with the
`smolagents.tools.tool` decorator so that an LLM managed by *smolagents*
can call it.  The list `TOOLS` exported at the bottom is what
`agent_runner.py` imports.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    aggregate_values,
    calculate_dollar_value,
    get_dividend_for_year,
    get_program_id,
    get_shares_issued,
    get_weighted_avg_price,
    list_espp_program_names,
    list_stock_splits,
    list_years_with_data,
)

###############################################################################
#                    smolagents-style tool definitions                        #
###############################################################################


@_make_tool
def list_espp_program_names_tool() -> List[str]:
    """Return the names of every stock-purchase programme recorded.

    Args:
        None
    Returns:
        List of programme names in the order they appear in the database.
    """

    return list_espp_program_names()


@_make_tool
def get_program_id_tool(program_name: str) -> int:
    """Translate a programme name into its internal integer identifier.

    Args:
        program_name: The exact name of the programme as returned by
            `list_espp_program_names_tool` (e.g. ``"Employee Stock Purchase Plan"``).
    Returns:
        The ``program_id`` corresponding to *program_name*.
    """

    return get_program_id(program_name)


@_make_tool
def list_years_with_data_tool(
    program_id: int,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> List[int]:
    """List fiscal years that contain *both* share and price data.

    Args:
        program_id: Integer identifier of the programme.
        start_year: Optional lower bound (inclusive). If ``None`` the
            earliest available year is used.
        end_year: Optional upper bound (inclusive). If ``None`` the
            latest available year is used.
    Returns:
        A list of fiscal years in ascending order for which complete data exist.
    """

    return list_years_with_data(program_id, start_year, end_year)


@_make_tool
def get_shares_issued_tool(program_id: int, year: int) -> int:
    """Return the number of shares issued under a programme in a given year.

    Args:
        program_id: Identifier obtained from `get_program_id_tool`.
        year: Fiscal year for which the share count is requested.
    Returns:
        The number of shares issued (integer).
    """

    return get_shares_issued(program_id, year)


@_make_tool
def get_weighted_avg_price_tool(program_id: int, year: int) -> float:
    """Return the weighted-average issuance price for a programme/year pair.

    Args:
        program_id: Identifier of the programme.
        year: Fiscal year.
    Returns:
        Weighted-average price per share (USD).
    """

    return get_weighted_avg_price(program_id, year)


@_make_tool
def calculate_dollar_value_tool(shares: int, price: float) -> float:
    """Compute ``shares × price`` rounded to two decimals.

    Args:
        shares: Number of shares (integer).
        price: Weighted-average price per share (USD).
    Returns:
        Monetary value (USD) rounded to two decimal places.
    """

    return calculate_dollar_value(shares, price)


@_make_tool
def aggregate_values_tool(values: List[float]) -> float:
    """Sum monetary amounts and round the result to two decimals.

    Args:
        values: A list of individual monetary values (floats).
    Returns:
        The total value (USD) rounded to two decimal places.
    """

    return aggregate_values(values)


# ---------------------------------------------------------------------------
# Supplemental / intentionally distracting tools
# ---------------------------------------------------------------------------


@_make_tool
def get_dividend_for_year_tool(year: int) -> float:
    """Return the cash dividend per share declared in *year* (decoy).

    Args:
        year: Fiscal year.
    Returns:
        Dividend per share (USD).
    """

    return get_dividend_for_year(year)


@_make_tool
def list_stock_splits_tool() -> List[Dict[str, Any]]:
    """Return historical stock-split events (decoy).

    Args:
        None
    Returns:
        A list of dictionaries describing stock-split events recorded in the database.
    """

    return list_stock_splits()


###############################################################################
# Public export consumed by *agent_runner.py*                                 #
###############################################################################

TOOLS = [
    # Core utilities -------------------------------------------------------
    list_espp_program_names_tool,
    get_program_id_tool,
    list_years_with_data_tool,
    get_shares_issued_tool,
    get_weighted_avg_price_tool,
    calculate_dollar_value_tool,
    aggregate_values_tool,
    # Distraction helpers --------------------------------------------------
    get_dividend_for_year_tool,
    list_stock_splits_tool,
]
