from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the utilities defined in *tools_augmented.py* as **smolagents** tools
so that they can be called by the LLM agent built in *agent_runner.py*.

The :pydata:`TOOLS` list – imported by *agent_runner.py* – must contain
callables that have been wrapped with the ``@smolagents.tools.tool`` decorator.
When the decorator is applied *smolagents* parses the function **signature**
*and* its **docstring** to build a JSON schema that the LLM can consume.  Each
parameter therefore needs an explicit description inside an ``Args:`` section.

This file adds thin wrappers around the real implementations from
*tools_augmented.py* so we can attach those rich doc-strings while keeping all
business logic in a single place.
"""

from pathlib import Path
from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-layer imports – actual business logic lives here
# ---------------------------------------------------------------------------
import synthetic_db_generator_augmented as _db_gen
from tools_augmented import (
    DB_PATH,
    list_available_asset_types,
    get_asset_type_id,
    get_fx_impact,
    get_ending_aum,
    get_market_change,
    get_average_daily_fx_rate,
    calculate_percentage,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Ensure the SQLite database exists exactly once at import time
# ---------------------------------------------------------------------------

def _ensure_db() -> None:
    """Create the augmented SQLite database **iff** it is absent.

    The helper is executed once, at import time, so that every subsequent tool
    call can assume the DB file referenced by :pydata:`tools_augmented.DB_PATH`
    already exists.
    """

    if not Path(DB_PATH).exists():
        _db_gen.build_db(DB_PATH)


_ensure_db()

# ---------------------------------------------------------------------------
# smolagents-compatible wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_available_asset_types_tool() -> List[str]:
    """Return **all** asset-type labels present in the database.

    Returns:
        A list of asset-type names sorted alphabetically.
    """

    return list_available_asset_types()


@_make_tool
def get_asset_type_id_tool(asset_type_name: str) -> Optional[int]:
    """Translate a human-readable asset-type name into its internal identifier.

    Args:
        asset_type_name: The plain-text label of the asset class
            (for example ``"multi_asset"``).

    Returns:
        The integer ``asset_type_id`` if the name exists in the database;
        otherwise **None**.
    """

    return get_asset_type_id(asset_type_name)


@_make_tool
def get_fx_impact_tool(year: int, asset_type_id: int) -> Optional[float]:
    """Fetch the FX-impact component (in millions) for a given key.

    Args:
        year: The calendar year of interest (e.g. ``2014``).
        asset_type_id: The internal identifier obtained via
            :pyfunc:`get_asset_type_id_tool`.

    Returns:
        The FX-impact expressed in *millions* or **None** when the
        ``(year, asset_type_id)`` tuple does not exist.
    """

    return get_fx_impact(year, asset_type_id)


@_make_tool
def get_ending_aum_tool(year: int, asset_type_id: int) -> Optional[float]:
    """Fetch the year-end Assets-Under-Management (AUM) figure.

    Args:
        year: The calendar year of interest (e.g. ``2014``).
        asset_type_id: The internal identifier obtained via
            :pyfunc:`get_asset_type_id_tool`.

    Returns:
        Ending AUM in *millions* or **None** if data are unavailable.
    """

    return get_ending_aum(year, asset_type_id)


@_make_tool
def get_market_change_tool(year: int, asset_type_id: int) -> Optional[float]:
    """Fetch the market-appreciation component of AUM (in millions).

    Args:
        year: The calendar year (e.g. ``2014``).
        asset_type_id: The internal identifier obtained via
            :pyfunc:`get_asset_type_id_tool`.

    Returns:
        Market-driven change in AUM expressed in *millions* or **None** if the
        data point is missing.
    """

    return get_market_change(year, asset_type_id)


@_make_tool
def get_average_daily_fx_rate_tool(currency: str, start_date: str, end_date: str) -> Optional[float]:
    """Return the average daily FX rate for a given currency and date range.

    Args:
        currency: ISO-4217 currency code (for example ``"EUR"``).
        start_date: Start of the period in ``YYYY-MM-DD`` format.
        end_date: End of the period (inclusive) in ``YYYY-MM-DD`` format.

    Returns:
        The average FX rate as a float, or **None** if no observations exist
        for the specified range.
    """

    return get_average_daily_fx_rate(currency, start_date, end_date)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> float:
    """Express *numerator* as a percentage of *denominator*.

    Args:
        numerator: The part value.
        denominator: The whole value. Must be non-zero.

    Returns:
        The resulting percentage (e.g. ``-3.4`` for *-3.4 %*).
    """

    return calculate_percentage(numerator, denominator)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage into a string with a trailing percent sign.

    Args:
        value: The percentage value to format (e.g. ``-3.37``).
        decimals: Number of decimal places to include; defaults to ``1``.

    Returns:
        A string like ``"-3.4%"``.
    """

    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Public export consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_asset_types_tool,
    get_asset_type_id_tool,
    get_fx_impact_tool,
    get_ending_aum_tool,
    get_market_change_tool,
    get_average_daily_fx_rate_tool,
    calculate_percentage_tool,
    format_percentage_tool,
]
