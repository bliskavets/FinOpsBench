from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose a list named ``TOOLS`` that contains the *smolagents*-compatible tool
objects used by ``agent_runner.py``.

Each wrapper does **three** things:
1. Ensures the *augmented* synthetic database exists (lazy creation).
2. Delegates the real work to the helper in ``tools_augmented.py``.
3. Uses the ``@smolagents.tools.tool`` decorator so the function can be
   selected via OpenAI-style function-calling.

All docstrings follow the Google-style ``Args:`` / ``Returns:`` conventions so
that *smolagents* can reliably generate JSON schemas for every parameter and
return value.
"""

from pathlib import Path
from typing import List, Dict, Any, Optional
import sqlite3

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 🗄️  Ensure the database with the **augmented schema** exists                
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"


def _augmented_db_exists() -> bool:
    """True iff ``synthetic_finance.db`` already has the *augmented* schema."""
    db_file = Path(DB_PATH)
    if not db_file.exists():
        return False
    try:
        with sqlite3.connect(db_file) as conn:
            cur = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='funds';"
            )
            return cur.fetchone() is not None
    except sqlite3.DatabaseError:
        # Corrupt or incompatible file
        return False


def _ensure_augmented_db() -> None:
    """Create the augmented DB on-the-fly if it is missing."""
    if _augmented_db_exists():
        return

    # Import lazily so that we incur the cost only when required.
    import synthetic_db_generator_augmented as _gen

    _gen.main()


# Run the guard *once* at import time so the tools work immediately.
_ensure_augmented_db()

# ---------------------------------------------------------------------------
# Import the underlying domain helpers (after the DB check)                  
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fund_names_by_type,
    get_fund_annual_redemption_years,
    get_fund_redemption_amount_billion,
    get_fund_latest_redemption,
    get_fund_report_dates,
    get_fund_fair_value_million,
    convert_billion_to_million,
    convert_million_to_billion,
    total_fair_value_by_type,
    average_redemption_amount_billion_by_type,
)

# ---------------------------------------------------------------------------
# Thin wrappers with **fully-specified** docstrings                           
# ---------------------------------------------------------------------------


@_make_tool
def list_fund_names_by_type_tool(fund_type: str) -> List[str]:
    """Return the names of every fund whose *fund_type* matches the argument.

    Args:
        fund_type: Category label of the fund (e.g., "hedge", "credit").

    Returns:
        A list of fund names sorted alphabetically.
    """
    return list_fund_names_by_type(fund_type)


@_make_tool
def get_fund_annual_redemption_years_tool(fund_name: str) -> List[int]:
    """List the fiscal years in which *fund_name* had a redemption.

    Args:
        fund_name: Exact, case-sensitive name of the fund.

    Returns:
        Sorted list of four-digit years (integers). Empty if no redemptions.
    """
    return get_fund_annual_redemption_years(fund_name)


@_make_tool
def get_fund_redemption_amount_billion_tool(fund_name: str, year_end: int) -> Optional[float]:
    """Redemption amount for a specific fund and year.

    Args:
        fund_name: Exact fund name.
        year_end:  Four-digit fiscal year (e.g., 2012).

    Returns:
        Redemption amount in *billions* of USD, or ``None`` if no record exists.
    """
    return get_fund_redemption_amount_billion(fund_name, year_end)


@_make_tool
def get_fund_latest_redemption_tool(fund_name: str) -> Optional[Dict[str, Any]]:
    """Most-recent redemption record for the specified fund.

    Args:
        fund_name: Exact fund name.

    Returns:
        ``{"year_end": int, "amount_billion": float}`` for the most recent
        redemption, or ``None`` if the fund has no redemptions.
    """
    return get_fund_latest_redemption(fund_name)


@_make_tool
def get_fund_report_dates_tool(fund_name: str) -> List[str]:
    """Retrieve all report dates for which holdings exist.

    Args:
        fund_name: Exact fund name.

    Returns:
        List of ISO-formatted date strings ("YYYY-MM-DD").
    """
    return get_fund_report_dates(fund_name)


@_make_tool
def get_fund_fair_value_million_tool(fund_name: str, report_date: str) -> Optional[float]:
    """Fair value of the fund on a given date.

    Args:
        fund_name: Exact fund name.
        report_date: ISO date string, e.g., "2012-12-31".

    Returns:
        Fair value in *millions* of USD, or ``None`` if no record exists.
    """
    return get_fund_fair_value_million(fund_name, report_date)


@_make_tool
def convert_billion_to_million_tool(amount_billion: float) -> float:
    """Convert an amount from *billions* to *millions*.

    Args:
        amount_billion: Monetary amount expressed in billions of USD.

    Returns:
        Equivalent amount expressed in millions of USD.
    """
    return convert_billion_to_million(amount_billion)


@_make_tool
def convert_million_to_billion_tool(amount_million: float) -> float:
    """Convert an amount from *millions* to *billions*.

    Args:
        amount_million: Monetary amount expressed in millions of USD.

    Returns:
        Equivalent amount expressed in billions of USD.
    """
    return convert_million_to_billion(amount_million)


@_make_tool
def total_fair_value_by_type_tool(fund_type: str, report_date: str) -> float:
    """Aggregate fair value for *all* funds of a given type.

    Args:
        fund_type: Category label (e.g., "hedge").
        report_date: ISO date string specifying the measurement date.

    Returns:
        Sum of fair values (in millions USD) across every fund of that type
        on the specified date. Returns ``0.0`` if no data are available.
    """
    return total_fair_value_by_type(fund_type, report_date)


@_make_tool
def average_redemption_amount_billion_by_type_tool(fund_type: str) -> Optional[float]:
    """Average annual redemption size for the given fund type.

    Args:
        fund_type: Category label (e.g., "credit").

    Returns:
        Average redemption amount in billions USD, or ``None`` if the fund
        type has no redemption records.
    """
    return average_redemption_amount_billion_by_type(fund_type)


# ---------------------------------------------------------------------------
# Public list consumed by ``agent_runner.py``                                
# ---------------------------------------------------------------------------
TOOLS = [
    list_fund_names_by_type_tool,
    get_fund_annual_redemption_years_tool,
    get_fund_redemption_amount_billion_tool,
    get_fund_latest_redemption_tool,
    get_fund_report_dates_tool,
    get_fund_fair_value_million_tool,
    convert_billion_to_million_tool,
    convert_million_to_billion_tool,
    total_fair_value_by_type_tool,
    average_redemption_amount_billion_by_type_tool,
]
