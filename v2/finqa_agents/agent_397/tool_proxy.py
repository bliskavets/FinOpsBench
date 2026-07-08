from __future__ import annotations

"""tool_proxy.py
────────────────────────────────────────────────────────────────────────────
Expose the helpers implemented in *tools_augmented.py* as **smolagents**
Tools.  Each wrapper ONLY forwards the call – its purpose is to attach a
fully-specified Google-style docstring so that `smolagents` can autogenerate
valid JSON schema for argument / return types.

NOTE:  Every *Args:* section below explicitly documents **all** parameters
because `smolagents` raises a ``DocstringParsingException`` if any argument
is missing a description.
"""

from typing import List

from tools_augmented import (
    list_all_business_segments,
    get_segment_id,
    list_all_metric_names,
    get_metric_id,
    list_years_with_data,
    get_metric_value,
    list_programs_for_segment,
    get_annual_deliveries,
)

# ---------------------------------------------------------------------------
# smolagents integration – convert plain python callables into Tool objects
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it "
        "with `pip install smolagents`."
    ) from exc


@_make_tool
def list_all_business_segments_tool() -> List[str]:
    """Return every business-segment name stored in the system.

    Returns:
        List[str]: Alphabetically-sorted segment names such as
        ``["Aeronautics", "Space", ...]``.
    """

    return list_all_business_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a *segment name* to its internal numeric identifier.

    Args:
        segment_name (str): Exact name of the segment as returned by
            :pyfunc:`list_all_business_segments_tool` (e.g. ``"Aeronautics"``).

    Returns:
        int: Unique identifier used by the database for the given segment.
    """

    return get_segment_id(segment_name)


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return all financial-metric names tracked by the system.

    Returns:
        List[str]: Metric names, e.g. ``["backlog", "net_sales", "operating_profit"]``.
    """

    return list_all_metric_names()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a *metric name* to its internal numeric identifier.

    Args:
        metric_name (str): Name exactly as returned by
            :pyfunc:`list_all_metric_names_tool`, e.g. ``"operating_profit"``.

    Returns:
        int: Numeric identifier for the metric inside the database.
    """

    return get_metric_id(metric_name)


@_make_tool
def list_years_with_data_tool(
    segment_id: int, 
    metric_id: int, 
    start_year: int, 
    end_year: int,
) -> List[int]:
    """List fiscal years that have data for a *segment/metric* within a range.

    Args:
        segment_id (int): Identifier returned by :pyfunc:`get_segment_id_tool`.
        metric_id (int): Identifier returned by :pyfunc:`get_metric_id_tool`.
        start_year (int): First fiscal year in the inclusive range.
        end_year (int): Last fiscal year in the inclusive range.

    Returns:
        List[int]: Sorted list of years that contain a value.
    """

    return list_years_with_data(segment_id, metric_id, start_year, end_year)


@_make_tool
def get_metric_value_tool(segment_id: int, metric_id: int, year: int) -> int:
    """Retrieve the numeric value (in millions) for *one* segment/metric/year.

    Args:
        segment_id (int): Segment identifier.
        metric_id (int): Metric identifier.
        year (int): Fiscal year, e.g. ``2010``.

    Returns:
        int: Value expressed in **millions of USD**.
    """

    return get_metric_value(segment_id, metric_id, year)


@_make_tool
def list_programs_for_segment_tool(segment_name: str) -> List[str]:
    """Return every program that belongs to the specified segment (decoy helper).

    Args:
        segment_name (str): Business-segment name, e.g. ``"Aeronautics"``.

    Returns:
        List[str]: Program names for the supplied segment.
    """

    return list_programs_for_segment(segment_name)


@_make_tool
def get_annual_deliveries_tool(program_name: str, year: int) -> int:
    """Return the number of units delivered for a program in a given year.

    Args:
        program_name (str): Program name (e.g. ``"F-35 Lightning II"``).
        year (int): Fiscal year of interest.

    Returns:
        int: Unit deliveries for *program_name* in *year*.
    """

    return get_annual_deliveries(program_name, year)


# ---------------------------------------------------------------------------
# Public aggregate – the list imported by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_business_segments_tool,
    get_segment_id_tool,
    list_all_metric_names_tool,
    get_metric_id_tool,
    list_years_with_data_tool,
    get_metric_value_tool,
    list_programs_for_segment_tool,
    get_annual_deliveries_tool,
]