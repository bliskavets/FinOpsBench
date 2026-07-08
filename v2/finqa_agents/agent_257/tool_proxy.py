from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------------
Expose the helper functions in *tools_augmented.py* as **smolagents** tools
so that `agent_runner.py` can construct a `ToolCallingAgent` that is able to
reason over, and call, the underlying database-backed helpers.

Each wrapper does a thin forward of its arguments to the original helper and
is decorated with `@_make_tool`, which turns a normal Python function into a
`smolagents.tools.Tool` object that carries a JSON schema generated from the
function signature **and** its docstring.  For that reason every parameter
and the return value are explicitly documented below (Google-style *Args*/
*Returns* sections) to satisfy the schema generator.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_segment_id,
    lookup_year_id,
    lookup_metric_type_id,
    get_metric_amount,
    sum_metric_amounts,
    list_all_segments,  # distractor
    get_capex_amount,   # distractor
)

###############################################################################
# Core tools – required to solve the benchmark question                      #
###############################################################################


@_make_tool
def lookup_segment_id_tool(name: str) -> int:  # noqa: D401
    """Return the internal ``segment_id`` for a geographic segment.

    Args:
        name: Human-readable segment name (case-insensitive exact match,
            e.g. ``"americas"``).

    Returns:
        Integer primary-key identifying the segment in the ``segments``
        reference table.
    """

    return lookup_segment_id(name)


@_make_tool
def lookup_year_id_tool(year: int) -> int:  # noqa: D401
    """Return the internal ``year_id`` for a fiscal year.

    Args:
        year: Four-digit fiscal year such as ``2008``.

    Returns:
        Integer primary-key from the ``years`` reference table.
    """

    return lookup_year_id(year)


@_make_tool
def lookup_metric_type_id_tool(code: str) -> int:  # noqa: D401
    """Return the internal ``metric_type_id`` for a metric code.

    Args:
        code: Short metric code such as ``"DA"`` (depreciation &
            amortisation) or ``"CAPEX"``.

    Returns:
        Integer primary-key from the ``metric_types`` reference table.
    """

    return lookup_metric_type_id(code)


@_make_tool
def get_metric_amount_tool(
    segment_id: int,
    year_id: int,
    metric_type_id: int,
) -> float:  # noqa: D401,E501
    """Fetch a metric amount for a given *segment*, *year* and *metric*.

    Args:
        segment_id: Primary-key obtained from :pyfunc:`lookup_segment_id_tool`.
        year_id: Primary-key obtained from :pyfunc:`lookup_year_id_tool`.
        metric_type_id: Primary-key obtained from
            :pyfunc:`lookup_metric_type_id_tool`.

    Returns:
        Metric amount expressed in *millions* of U.S. dollars.
    """

    return get_metric_amount(segment_id, year_id, metric_type_id)


@_make_tool
def sum_metric_amounts_tool(
    segment_ids: List[int],
    year_id: int,
    metric_type_id: int,
) -> float:  # noqa: D401,E501
    """Aggregate a metric across multiple segments for a given year.

    Args:
        segment_ids: List of segment primary-keys.
        year_id: Year primary-key.
        metric_type_id: Metric-type primary-key.

    Returns:
        Sum of the requested metric for all specified segments (millions
        of USD).
    """

    return sum_metric_amounts(segment_ids, year_id, metric_type_id)

###############################################################################
# Supplementary / distraction tools – **not required** for the optimal plan  #
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:  # noqa: D401
    """Return every segment name stored in the synthetic data-warehouse.

    Returns:
        A list of segment names sorted alphabetically (used mainly as a
        distractor; not needed to compute the benchmark answer).
    """

    return list_all_segments()


@_make_tool
def get_capex_amount_tool(segment_name: str, year: int) -> float:  # noqa: D401
    """Return *capital expenditure* (CAPEX) for a segment & year.

    This tool is provided solely as a distractor; it is **not** necessary for
    solving the depreciation-and-amortisation percentage task.

    Args:
        segment_name: Segment name (case-insensitive exact match).
        year: Fiscal year.

    Returns:
        CAPEX amount in millions of U.S. dollars.
    """

    return get_capex_amount(segment_name, year)

###############################################################################
# Public export consumed by `agent_runner.py`                                #
###############################################################################

TOOLS = [
    lookup_segment_id_tool,
    lookup_year_id_tool,
    lookup_metric_type_id_tool,
    get_metric_amount_tool,
    sum_metric_amounts_tool,
    list_all_segments_tool,  # distractor
    get_capex_amount_tool,   # distractor
]
