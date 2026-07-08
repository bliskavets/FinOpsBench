"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helpers implemented in *tools_augmented.py* as
`smolagents`-compatible callable tools so that *agent_runner.py* can simply
import the `TOOLS` list and build a `ToolCallingAgent` on top of it.

Each wrapper adds a fully-specified Google-style docstring so that
`smolagents` can auto-derive a JSON schema for the function’s inputs and
outputs.
"""
from __future__ import annotations

from pathlib import Path as _P
from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 0️⃣  Ensure the **augmented** synthetic database exists before any helper
#     that queries it is imported.  Re-create the file if it is missing or is
#     an older/minimal version that lacks the augmented tables.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database  # noqa: E402

_DB_FILE = _P("synthetic_finance.db")

if not _DB_FILE.exists():
    create_database(_DB_FILE)
else:
    import sqlite3

    with sqlite3.connect(_DB_FILE) as _conn:
        cur = _conn.cursor()
        cur.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type = 'table' AND name = 'segment_metrics'
            """
        )
        if cur.fetchone() is None:  # old/minimal version present ➜ rebuild
            _DB_FILE.unlink()
            create_database(_DB_FILE)

# ---------------------------------------------------------------------------
# 1️⃣  Import the raw helpers *after* the DB integrity check so that they find
#     a consistent schema.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402, isort: skip
    list_business_segments,
    list_available_metrics,
    list_years_for_segment_metric,
    get_metric_value_for_segment_year,
    compute_average,
    round_to_int,
    # distraction helpers
    get_metric_value_for_segment_quarter,
    list_segments_with_backlog_above,
)

# ---------------------------------------------------------------------------
# 2️⃣  Thin wrappers with rich docstrings so that *smolagents* can extract a
#     valid JSON schema.  Use the @_make_tool decorator from smolagents.
# ---------------------------------------------------------------------------


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of every business segment present in the database.

    Returns:
        List[str]: Alphabetically-sorted list of segment names.
    """

    return list_business_segments()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every metric identifier that can be queried.

    Returns:
        List[str]: Metric identifiers such as ``"net_sales"`` or
        ``"operating_profit"``.
    """

    return list_available_metrics()


@_make_tool
def list_years_for_segment_metric_tool(segment_name: str, metric_name: str) -> List[int]:
    """List calendar years that have *annual* data for a given metric.

    Args:
        segment_name (str): Business-segment name (e.g. ``"Space Systems"``).
        metric_name (str): Metric identifier (e.g. ``"net_sales"``).

    Returns:
        List[int]: Sorted list of calendar years with data for the specified
        segment/metric combination.
    """

    return list_years_for_segment_metric(segment_name, metric_name)


@_make_tool
def get_metric_value_for_segment_year_tool(
    segment_name: str, calendar_year: int, metric_name: str
) -> float:
    """Return the *annual* value for a given segment/year/metric.

    Args:
        segment_name (str): Business-segment name (e.g. ``"Space Systems"``).
        calendar_year (int): Calendar year (e.g. ``2013``).
        metric_name (str): Metric identifier (e.g. ``"net_sales"``).

    Returns:
        float: Numeric value stored in the database.  Units depend on the
        metric; ``net_sales`` and ``operating_profit`` are in millions of USD.
    """

    return get_metric_value_for_segment_year(segment_name, calendar_year, metric_name)


@_make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        numbers (List[float]): Non-empty list of numeric values.

    Returns:
        float: Arithmetic mean of the provided numbers.
    """

    return compute_average(numbers)


@_make_tool
def round_to_int_tool(value: float) -> int:
    """Round a floating-point value to the nearest integer.

    Args:
        value (float): Number to round.

    Returns:
        int: Rounded integer using conventional rounding rules.
    """

    return round_to_int(value)


# ------------------------- Distraction helpers ----------------------------


@_make_tool
def get_metric_value_for_segment_quarter_tool(
    segment_name: str, calendar_year: int, quarter: int, metric_name: str
) -> float:
    """Return the *quarterly* value for a given segment/year/quarter/metric.

    Args:
        segment_name (str): Business-segment name.
        calendar_year (int): Calendar year (e.g. ``2013``).
        quarter (int): Quarter number (1–4).
        metric_name (str): Metric identifier.

    Returns:
        float: Metric value for the specified quarter.
    """

    return get_metric_value_for_segment_quarter(segment_name, calendar_year, quarter, metric_name)


@_make_tool
def list_segments_with_backlog_above_tool(threshold: float, calendar_year: int) -> List[str]:
    """List segments whose backlog exceeds a threshold in a given year.

    Args:
        threshold (float): Backlog threshold expressed in millions.
        calendar_year (int): Calendar year to check.

    Returns:
        List[str]: Segment names whose year-end backlog exceeds
        ``threshold``.
    """

    return list_segments_with_backlog_above(threshold, calendar_year)


# ---------------------------------------------------------------------------
# 3️⃣  Aggregate all wrappers so that `agent_runner.py` can just do
#     `from tool_proxy import TOOLS`.
# ---------------------------------------------------------------------------
TOOLS = [
    list_business_segments_tool,
    list_available_metrics_tool,
    list_years_for_segment_metric_tool,
    get_metric_value_for_segment_year_tool,
    compute_average_tool,
    round_to_int_tool,
    # distractions
    get_metric_value_for_segment_quarter_tool,
    list_segments_with_backlog_above_tool,
]
