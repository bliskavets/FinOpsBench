from __future__ import annotations

"""tool_proxy.py

Convert the low-level helper functions implemented in *tools_augmented.py* into
*smolagents* tools so that `agent_runner.py` can import and use them.

Every public tool **must** have a well-formed docstring that documents all
parameters; otherwise *smolagents* will refuse to create the JSON schema needed
for tool calling.  A previous version was missing these descriptions which
triggered a `DocstringParsingException` – this has now been fixed.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers (already tested elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    get_segment_id,
    list_available_years_for_segment,
    get_segment_metric_value,
    list_business_lines_in_segment,
    get_line_metric_value,
    sum_line_metric_for_segment,
)

###############################################################################
# Wrapper helpers – one per underlying function
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return the names of every business segment stored in the database.

    Args:
        None
    Returns:
        A list of business-segment names, e.g. ``["Electronic Systems", "Aeronautics"]``.
    """

    return list_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Return the internal numeric *segment_id* for the provided segment.

    Args:
        segment_name: The human-readable name of the segment (e.g. ``"Electronic Systems"``).
    Returns:
        Integer primary-key identifier that uniquely identifies the segment in the DB.
    """

    return get_segment_id(segment_name)


@_make_tool
def list_available_years_for_segment_tool(segment_name: str) -> List[int]:
    """List fiscal years for which **any** metric exists for the given segment.

    Args:
        segment_name: Name of the business segment.
    Returns:
        Sorted list of years (integers) for which data is available.
    """

    return list_available_years_for_segment(segment_name)


@_make_tool
def get_segment_metric_value_tool(segment_name: str, year: int, metric_name: str) -> int:
    """Retrieve a segment-level metric such as ``net_sales`` or ``operating_profit``.

    Args:
        segment_name: Segment whose metric we want (e.g. ``"Electronic Systems"``).
        year: Fiscal year of interest (e.g. ``2009``).
        metric_name: The metric's identifier (e.g. ``"net_sales"``).
    Returns:
        The metric value expressed in USD *millions*.
    """

    return get_segment_metric_value(segment_name, year, metric_name)


@_make_tool
def list_business_lines_in_segment_tool(segment_name: str) -> List[str]:
    """Return all business-line *codes* that belong to a given segment.

    Args:
        segment_name: Name of the segment (e.g. ``"Electronic Systems"``).
    Returns:
        A list of business-line codes, e.g. ``["MS2", "MFC", "GTL"]``.
    """

    return list_business_lines_in_segment(segment_name)


@_make_tool
def get_line_metric_value_tool(line_code: str, year: int, metric_name: str) -> int:
    """Return a metric value for a specific business line.

    Args:
        line_code: Short code that identifies the line (e.g. ``"MFC"``).
        year: Fiscal year to query.
        metric_name: Metric identifier, such as ``"net_sales"``.
    Returns:
        Metric value expressed in USD *millions*.
    """

    return get_line_metric_value(line_code, year, metric_name)


@_make_tool
def sum_line_metric_for_segment_tool(segment_name: str, year: int, metric_name: str) -> int:
    """Aggregate ``metric_name`` across **all** business lines in the segment.

    Args:
        segment_name: The parent segment whose lines we will iterate over.
        year: Fiscal year.
        metric_name: The metric to sum (e.g. ``"net_sales"``).
    Returns:
        Sum of the requested metric across every business line, in USD millions.
    """

    return sum_line_metric_for_segment(segment_name, year, metric_name)


# ---------------------------------------------------------------------------
# Public list of tools – imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_segments_tool,
    get_segment_id_tool,
    list_available_years_for_segment_tool,
    get_segment_metric_value_tool,
    list_business_lines_in_segment_tool,
    get_line_metric_value_tool,
    sum_line_metric_for_segment_tool,
]