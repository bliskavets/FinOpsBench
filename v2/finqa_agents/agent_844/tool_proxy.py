"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose all helper functions from `tools_augmented.py` as *smolagents* tools
so that `agent_runner.py` can import and use them.  Every wrapper includes a
complete Google-style docstring – **smolagents expects this** to auto-generate
the JSON schema needed for tool calling.  We also make sure the augmented
SQLite database exists before any tool can be executed.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List

from smolagents.tools import tool as _make_tool

###############################################################################
# 1️⃣  Safety-net: build / upgrade the augmented database if necessary
###############################################################################
_DB_PATH = "synthetic_finance.db"


def _db_needs_upgrade(path: str = _DB_PATH) -> bool:
    """Return *True* if the DB either
    1. does **not** exist, **or**
    2. exists but lacks the `channels` table that is characteristic of the
       *augmented* schema produced by `synthetic_db_generator_augmented.py`.
    """
    if not os.path.exists(path):
        return True

    try:
        with sqlite3.connect(path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='channels';"
            )
            return cur.fetchone() is None  # True → table missing → needs upgrade
    except sqlite3.DatabaseError:
        # Corrupted / incompatible file – safest path is to rebuild.
        return True


if _db_needs_upgrade():
    import synthetic_db_generator_augmented as _db_builder

    _db_builder.build_database(_DB_PATH)

###############################################################################
# 2️⃣  Import the low-level domain helpers now that the DB is ready
###############################################################################
from tools_augmented import (
    list_channels,
    get_channel_id,
    get_years_with_total_volume,
    get_total_volume,
    get_channel_volume,
    compute_ratio,
    compute_average,
    get_channel_volume_percentage,
)

###############################################################################
# 3️⃣  Wrap every helper with @_make_tool so that *smolagents* can call it
###############################################################################


@_make_tool
def list_channels_tool() -> List[str]:
    """Return all trading-channel names available in the database.

    Args:
        None

    Returns:
        List[str]: A lexicographically sorted list, e.g. ``["electronic", "floor", "hub", "offshore"]``.
    """

    return list_channels()


@_make_tool
def get_channel_id_tool(channel_name: str) -> int:
    """Translate a channel *name* into its internal numeric identifier.

    Args:
        channel_name (str): Human-readable channel name, e.g. ``"hub"``.

    Returns:
        int: Unique id that represents the requested channel inside the DB schema.
    """

    return get_channel_id(channel_name)


@_make_tool
def get_years_with_total_volume_tool(start_year: int, end_year: int) -> List[int]:
    """List every calendar year in the inclusive range that has *total-volume* data.

    Args:
        start_year (int): First year of the range (e.g. 2008).
        end_year   (int): Last  year of the range (e.g. 2010).

    Returns:
        List[int]: Sorted list of years for which total-volume data exists.
    """

    return get_years_with_total_volume(start_year, end_year)


@_make_tool
def get_total_volume_tool(year: int) -> float:
    """Return the total trading volume for *year*.

    Args:
        year (int): Calendar year of interest.

    Returns:
        float: Total volume executed in that year (same units as stored in DB).
    """

    return get_total_volume(year)


@_make_tool
def get_channel_volume_tool(year: int, channel_id: int) -> float:
    """Return the absolute trading volume executed via a *channel* in *year*.

    Args:
        year (int):  Calendar year (e.g. 2010).
        channel_id (int): Numeric id previously obtained with ``get_channel_id_tool``.

    Returns:
        float: Volume routed through the specified channel during the year.
    """

    return get_channel_volume(year, channel_id)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, as_percent: bool = True) -> float:
    """Compute ``numerator / denominator`` and optionally convert it to a percentage.

    Args:
        numerator (float): Numerator of the fraction.
        denominator (float): Denominator (must be non-zero).
        as_percent (bool, optional): If ``True`` multiply the ratio by 100. Defaults to ``True``.

    Returns:
        float: Result rounded to one decimal place.
    """

    return compute_ratio(numerator, denominator, as_percent)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Return the arithmetic mean of *values*.

    Args:
        values (List[float]): Collection of numbers to average.

    Returns:
        float: Average rounded to one decimal place.
    """

    return compute_average(values)


@_make_tool
def get_channel_volume_percentage_tool(year: int, channel_name: str) -> float:
    """Convenience wrapper returning a channel's share of yearly volume.

    Args:
        year (int): Calendar year (e.g. 2008).
        channel_name (str): Human-readable channel name (e.g. ``"hub"``).

    Returns:
        float: Percentage of total volume executed through the channel in that year, rounded to one decimal place.
    """

    return get_channel_volume_percentage(year, channel_name)

###############################################################################
# 4️⃣  Public list of tools expected by `agent_runner.py`
###############################################################################
TOOLS = [
    list_channels_tool,
    get_channel_id_tool,
    get_years_with_total_volume_tool,
    get_total_volume_tool,
    get_channel_volume_tool,
    compute_ratio_tool,
    compute_average_tool,
    get_channel_volume_percentage_tool,
]
