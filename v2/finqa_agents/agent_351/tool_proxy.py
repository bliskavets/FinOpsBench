from __future__ import annotations

"""tool_proxy.py
This module exposes the *exact* same callable surface as `tools_augmented.py`,
but wrapped with the `@tool` decorator from HuggingFace **smolagents** so that
`agent_runner.py` can import a ready-to-use `TOOLS` list.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_current_maturities_amount,
    get_total_long_term_debt_maturities,
    list_debt_instruments,
    get_schedule_for_instrument,
    aggregate_due_by_year,
    get_total_due_in_year,
    get_weighted_average_interest_rate,
    get_commitment_fee_rate_bps,
    query_rate_grid,
)

###############################################################################
#                            TOOL WRAPPER DEFINITIONS                         #
###############################################################################

# Core – no-argument helpers --------------------------------------------------
get_current_maturities_amount_tool = _make_tool(get_current_maturities_amount)
get_total_long_term_debt_maturities_tool = _make_tool(get_total_long_term_debt_maturities)
list_debt_instruments_tool = _make_tool(list_debt_instruments)
aggregate_due_by_year_tool = _make_tool(aggregate_due_by_year)
get_commitment_fee_rate_bps_tool = _make_tool(get_commitment_fee_rate_bps)


# Functions that require parameters ------------------------------------------
@_make_tool
def get_schedule_for_instrument_tool(instrument_code: str) -> List[Tuple[int, int]]:
    """Return the amortisation schedule for a single debt instrument.

    Args:
        instrument_code (str): Unique identifier of the instrument (e.g. "TL_A").
    Returns:
        List[Tuple[int, int]]: (fiscal_year, due_thousands) pairs ordered by year.
    """
    return get_schedule_for_instrument(instrument_code)


@_make_tool
def get_total_due_in_year_tool(fiscal_year: int) -> int:
    """Return the consolidated amount of long-term debt due in a given fiscal year.

    Args:
        fiscal_year (int): Four-digit calendar year (e.g. 2019).
    Returns:
        int: Total amount due (in thousands of dollars).
    """
    return get_total_due_in_year(fiscal_year)


@_make_tool
def get_weighted_average_interest_rate_tool(year: int) -> float:
    """Return the weighted-average interest rate for the specified year.

    Args:
        year (int): Supported values are 2015 or 2016.
    Returns:
        float: Interest rate as a percentage (e.g. 1.6 for 1.6 %).
    """
    return get_weighted_average_interest_rate(year)


@_make_tool
def query_rate_grid_tool(leverage_ratio: float) -> Tuple[int, int]:
    """Return (libor_margin_bps, base_margin_bps) for a given leverage ratio.

    Args:
        leverage_ratio (float): Consolidated leverage ratio (Debt / EBITDA).
    Returns:
        Tuple[int, int]: Corresponding margins in basis points.
    """
    return query_rate_grid(leverage_ratio)

###############################################################################
#                                  TOOLS LIST                                 #
###############################################################################

TOOLS = [
    # Core tools
    get_current_maturities_amount_tool,
    get_total_long_term_debt_maturities_tool,
    # Supporting / informational tools
    list_debt_instruments_tool,
    get_schedule_for_instrument_tool,
    aggregate_due_by_year_tool,
    get_total_due_in_year_tool,
    # Distraction tools
    get_weighted_average_interest_rate_tool,
    get_commitment_fee_rate_bps_tool,
    query_rate_grid_tool,
]