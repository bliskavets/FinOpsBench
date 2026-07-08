from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions from *tools_augmented.py* as
callable "tools" for HuggingFace's **smolagents** runtime.  Each wrapper:

1. Lazily ensures that the synthetic SQLite database exists (idempotent).
2. Delegates all logic to the real implementation in *tools_augmented.py*.
3. Is registered with the `@tool` decorator so *smolagents* can derive the
   JSON schema needed for function-calling chat models.

The docstrings follow the (Google-style) convention that *smolagents* expects –
all required parameters are documented under an "Args:" section and the return
value is documented under a "Returns:" section.  This fixes the
`DocstringParsingException` raised earlier.
"""

from typing import List
from pathlib import Path

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Upstream helpers & DB generator
# ---------------------------------------------------------------------------
from tools_augmented import (
    DB_PATH,
    get_total_trading_days,
    get_trading_date_ids,
    get_divisions,
    get_division_gain,
    get_firm_gain_for_date,
    get_days_with_firm_gain_above,
    list_firm_gains,
    calculate_percentage,
    get_average_gain_for_division,
    list_division_gains,
)
from synthetic_db_generator_augmented import create_augmented_database

# ---------------------------------------------------------------------------
# Internal utility – make sure the SQLite DB is present before any query
# ---------------------------------------------------------------------------

def _ensure_db_ready() -> None:
    """Create the augmented DB on disk if it does not yet exist."""
    if not Path(DB_PATH).exists():
        create_augmented_database(str(DB_PATH))


# ---------------------------------------------------------------------------
# Tool wrappers (public)
# ---------------------------------------------------------------------------

@_make_tool
def get_total_trading_days_tool(year: int) -> int:
    """Return the number of trading days recorded for the given *year*.

    Args:
        year: Four-digit calendar year (e.g., ``2010``).

    Returns:
        Number of trading days stored in the database for *year* (e.g., ``261``).
    """
    _ensure_db_ready()
    return get_total_trading_days(year)


@_make_tool
def get_trading_date_ids_tool(year: int) -> List[int]:
    """Return an ordered list of internal ``date_id`` values for every trading
    day in *year*.

    Args:
        year: Four-digit calendar year.

    Returns:
        Chronologically ordered list of surrogate keys identifying trading days.
    """
    _ensure_db_ready()
    return get_trading_date_ids(year)


@_make_tool
def get_divisions_tool() -> List[str]:
    """Return the list of business divisions tracked in the database.

    Args:
    Returns:
        List of division labels (e.g., ``["CIO", "IB", "Mortgage"]``).
    """
    _ensure_db_ready()
    return get_divisions()


@_make_tool
def get_division_gain_tool(date_id: int, division: str) -> float:
    """Return the P&L (USD millions) for *division* on a given trading day.

    Args:
        date_id: Internal surrogate key of the trading date (as provided by
            ``get_trading_date_ids``).
        division: Division label (case-sensitive, e.g., ``"IB"``).

    Returns:
        Profit (positive) or loss (negative) in millions of USD for that
        division on the specified day.
    """
    _ensure_db_ready()
    return get_division_gain(date_id, division)


@_make_tool
def get_firm_gain_for_date_tool(date_id: int) -> float:
    """Return firm-wide P&L (sum across all divisions) for the specified day.

    Args:
        date_id: Surrogate key of the trading date.

    Returns:
        Firm-wide profit (positive) or loss (negative) in millions of USD.
    """
    _ensure_db_ready()
    return get_firm_gain_for_date(date_id)


@_make_tool
def get_days_with_firm_gain_above_tool(year: int, threshold_mil: float) -> int:
    """Count trading days in *year* where firm-wide gains exceeded *threshold*.

    Args:
        year: Four-digit calendar year.
        threshold_mil: Threshold expressed in millions of USD (strictly
            greater-than comparison).

    Returns:
        Number of trading days whose firm-wide profit was strictly above the
        threshold.
    """
    _ensure_db_ready()
    return get_days_with_firm_gain_above(year, threshold_mil)


@_make_tool
def list_firm_gains_tool(year: int) -> List[float]:
    """Return a chronological list of firm-wide daily P&L for *year*.

    Args:
        year: Four-digit calendar year.

    Returns:
        List of daily profits/losses in millions of USD ordered by date.
    """
    _ensure_db_ready()
    return list_firm_gains(year)


@_make_tool
def calculate_percentage_tool(part: int | float, whole: int | float, decimals: int = 1) -> float:
    """Compute ``part / whole * 100`` and round to the requested precision.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio (must be non-zero).
        decimals: Number of decimal places for rounding (default ``1``).

    Returns:
        Percentage value (e.g., ``4.6`` for 4.6%).
    """
    return calculate_percentage(part, whole, decimals)


###############################################################################
# Supplementary / distraction tools – included for completeness
###############################################################################

@_make_tool
def get_average_gain_for_division_tool(year: int, division: str) -> float:
    """Return the average daily P&L for *division* in *year* (USD millions).

    Args:
        year: Four-digit calendar year.
        division: Division label (e.g., ``"CIO"``).

    Returns:
        Average daily profit/loss for the specified division, rounded by SQLite.
    """
    _ensure_db_ready()
    return get_average_gain_for_division(year, division)


@_make_tool
def list_division_gains_tool(year: int, division: str) -> List[float]:
    """Return a chronological list of daily P&L for *division* during *year*.

    Args:
        year: Four-digit calendar year.
        division: Division label.

    Returns:
        List of profits/losses in millions of USD, one entry per trading day.
    """
    _ensure_db_ready()
    return list_division_gains(year, division)


# ---------------------------------------------------------------------------
# Public registry of tools (imported by agent_runner.py)
# ---------------------------------------------------------------------------

TOOLS = [
    get_total_trading_days_tool,
    get_trading_date_ids_tool,
    get_divisions_tool,
    get_division_gain_tool,
    get_firm_gain_for_date_tool,
    get_days_with_firm_gain_above_tool,
    list_firm_gains_tool,
    calculate_percentage_tool,
    # Distraction helpers
    get_average_gain_for_division_tool,
    list_division_gains_tool,
]
