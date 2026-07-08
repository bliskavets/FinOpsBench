from __future__ import annotations

"""Proxy layer that exposes the low-level helpers in *tools_augmented.py*
through the @_make_tool decorator required by **smolagents**.  The
``agent_runner.py`` script imports the variable ``TOOLS`` from this module and
feeds it directly into a ``ToolCallingAgent``.

For *every* helper function we therefore:
1. Import the real implementation (prefixed with an underscore).
2. Wrap it with ``@_make_tool`` providing a docstring that the smolagents JSON
   schema generator can successfully parse (every parameter must appear in an
   ``Args:`` block).
3. Append the decorated function to the exported ``TOOLS`` list **in the same
   order** that the reference agent (agent.py) uses.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Concrete helper imports – talk directly to the SQLite finance DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id as _get_company_id,
    list_available_years as _list_available_years,
    get_report_id as _get_report_id,
    discover_segment_codes as _discover_segment_codes,
    get_segment_revenue as _get_segment_revenue,
    # Decoys / extras ------------------------------------------------------
    get_segment_expenses as _get_segment_expenses,
    list_segments_in_report as _list_segments_in_report,
)

# ---------------------------------------------------------------------------
# 🛠  Tool wrappers expected by smolagents
# ---------------------------------------------------------------------------

@_make_tool
def get_company_id(name_substring: str) -> int:
    """Return the *company_id* whose name contains ``name_substring``.

    Args:
        name_substring: Case-insensitive substring of the company name (e.g. "ABC").

    Returns:
        Internal numeric identifier of the first matching company.
    """
    return _get_company_id(name_substring)


@_make_tool
def list_available_years(company_id: int) -> List[int]:
    """List every fiscal year for which the company filed a report.

    Args:
        company_id: Identifier returned by ``get_company_id``.

    Returns:
        Sorted list of fiscal years, e.g. ``[2010, 2011, 2012]``.
    """
    return _list_available_years(company_id)


@_make_tool
def get_report_id(company_id: int, year: int) -> int:
    """Fetch the ``report_id`` for a company in a given year.

    Args:
        company_id: Numeric primary key of the company.
        year: Fiscal year of interest (e.g. ``2012``).

    Returns:
        The unique ``report_id`` that identifies that annual report.
    """
    return _get_report_id(company_id, year)


@_make_tool
def discover_segment_codes() -> List[str]:
    """Return all canonical business-segment codes present in the database.

    Args:
        None

    Returns:
        A list of segment codes such as ``["e&p", "ig", "total", ...]``.
    """
    return _discover_segment_codes()


@_make_tool
def get_segment_revenue(report_id: int, segment_code: str) -> float:
    """Return the *revenue* recorded for ``segment_code`` within ``report_id``.

    Args:
        report_id: The identifier obtained via ``get_report_id``.
        segment_code: Canonical short code such as ``"e&p"`` or ``"total"``.

    Returns:
        Revenue in **millions of USD** for the specified segment and report.
    """
    return _get_segment_revenue(report_id, segment_code)

# ---------------------------------------------------------------------------
# Decoy / supplementary tools – not required for the optimal reasoning path
# ---------------------------------------------------------------------------

@_make_tool
def get_segment_expenses(report_id: int, segment_code: str) -> float:
    """Return *expenses* for the given segment (decoy – usually unnecessary).

    Args:
        report_id: Identifier of the annual report.
        segment_code: Canonical short code for the segment (e.g. ``"e&p"``).

    Returns:
        Expenses in millions of USD for that segment/report combination.
    """
    return _get_segment_expenses(report_id, segment_code)


@_make_tool
def list_segments_in_report(report_id: int) -> List[str]:
    """List all segment codes that appear (across any metric) in a report.

    Args:
        report_id: Identifier of the annual report.

    Returns:
        Sorted list of segment codes found in the report.
    """
    return _list_segments_in_report(report_id)

# ---------------------------------------------------------------------------
# Export the ordered list of tool objects expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id,
    list_available_years,
    get_report_id,
    discover_segment_codes,
    get_segment_revenue,
    # decoys
    get_segment_expenses,
    list_segments_in_report,
]
