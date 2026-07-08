from __future__ import annotations

"""tool_proxy.py – wraps the domain helpers from *tools_augmented.py* in
smolagents-compatible tool definitions and exposes them via the TOOLS list.

The CLI runner (agent_runner.py) simply imports TOOLS and passes it to a
ToolCallingAgent.  We therefore have to
    1. make sure the underlying SQLite database exists, and
    2. decorate every public helper in tools_augmented.py with
       `@smolagents.tools.tool` so that smolagents can build a JSON schema for
       each callable.
"""

import os
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Ensure the synthetic database is present
# ---------------------------------------------------------------------------

from synthetic_db_generator_augmented import create_augmented_db

DB_PATH = "synthetic_finance.db"


def _ensure_db() -> None:
    """Create the augmented SQLite database if it is missing or suspiciously small."""

    # If the DB file is absent or < 1 KB, regenerate it (idempotent).
    if (not os.path.exists(DB_PATH)) or os.path.getsize(DB_PATH) < 1024:
        create_augmented_db(DB_PATH)


# Build it *once* at import time so that all tools can immediately query.
_ensure_db()

# ---------------------------------------------------------------------------
# Import the raw helper functions that we are going to expose as tools
# ---------------------------------------------------------------------------

from tools_augmented import (
    list_quarters_for_year,
    get_quarterly_gain_and_loss_days,
    get_total_gain_trading_days_for_year,
    get_total_loss_trading_days_for_year,
    get_daily_pnl_row_count,
    get_sum_pnl_amount_for_quarter,
)

# ---------------------------------------------------------------------------
# Thin tool-wrappers (Google-style docstrings are required by smolagents)
# ---------------------------------------------------------------------------


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """Return the fiscal quarters that have data for *year*.

    Args:
        year: Calendar year (e.g., ``2009``).

    Returns:
        A list of integers (1–4) sorted ascending representing the quarters
        present in the market-risk dataset for the requested year.
    """
    return list_quarters_for_year(year)


@_make_tool
def get_quarterly_gain_and_loss_days_tool(year: int, quarter: int) -> Tuple[int, int]:
    """Return ``(gain_days, loss_days)`` for the specified quarter.

    Args:
        year: Calendar year (e.g., ``2009``).
        quarter: Fiscal quarter number (``1``, ``2``, ``3`` or ``4``).

    Returns:
        A tuple where the first element is the number of trading days that were
        gains and the second element is the number of trading days that were
        losses in the given quarter.
    """
    return get_quarterly_gain_and_loss_days(year, quarter)


@_make_tool
def get_total_gain_trading_days_for_year_tool(year: int) -> int:
    """Return the total count of *gain* trading days recorded in *year*.

    Args:
        year: Calendar year (e.g., ``2009``).

    Returns:
        An integer representing the number of trading days on which gains were
        recorded during the year.
    """
    return get_total_gain_trading_days_for_year(year)


@_make_tool
def get_total_loss_trading_days_for_year_tool(year: int) -> int:
    """Return the total count of *loss* trading days recorded in *year*.

    Args:
        year: Calendar year (e.g., ``2009``).

    Returns:
        An integer representing the number of trading days on which losses were
        recorded during the year.
    """
    return get_total_loss_trading_days_for_year(year)


# ------------------------------ Distractor tools ---------------------------
# These are not needed for the optimal chain-of-thought but are provided to
# match the interface defined in tools_augmented.py and to increase the search
# space that the agent needs to explore.
# ---------------------------------------------------------------------------


@_make_tool
def get_daily_pnl_row_count_tool(year: int, pnl_type: str) -> int:
    """Return the number of daily P&L rows for *year* and *pnl_type*.

    Args:
        year: Calendar year (e.g., ``2009``).
        pnl_type: Either ``"gain"`` or ``"loss"``.

    Returns:
        Integer count of daily rows in the *market_risk_daily* table matching
        the criteria.
    """
    return get_daily_pnl_row_count(year, pnl_type)


@_make_tool
def get_sum_pnl_amount_for_quarter_tool(year: int, quarter: int) -> float:
    """Return the *net* P&L amount (USD) for the specified quarter – a decoy.

    Args:
        year: Calendar year (e.g., ``2009``).
        quarter: Fiscal quarter number (``1``–``4``).

    Returns:
        Net P&L amount (positive or negative) aggregated across the quarter.
    """
    return get_sum_pnl_amount_for_quarter(year, quarter)


# ---------------------------------------------------------------------------
# List of tool objects that agent_runner.py expects
# ---------------------------------------------------------------------------

TOOLS = [
    list_quarters_for_year_tool,
    get_quarterly_gain_and_loss_days_tool,
    get_total_gain_trading_days_for_year_tool,
    get_total_loss_trading_days_for_year_tool,
    get_daily_pnl_row_count_tool,          # red herring
    get_sum_pnl_amount_for_quarter_tool,   # red herring
]
