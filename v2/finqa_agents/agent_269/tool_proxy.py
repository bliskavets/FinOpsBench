from __future__ import annotations

"""
tool_proxy.py
-------------
This module exposes a set of *smolagents-compatible* tools that simply wrap
around the raw helper functions defined in ``tools_augmented.py``.

The list ``TOOLS`` is imported by ``agent_runner.py`` and **must** contain the
six tool objects below – decorated with ``@_make_tool`` so that *smolagents*
can auto-generate the JSON-schemas that power tool-calling.

The *smolagents* utility that turns a plain Python function into a usable tool
is ``smolagents.tools.tool`` (imported here as ``_make_tool``).  When this
decorator is applied, the function’s *docstring* is parsed to create the JSON
schema; therefore **every argument must be documented** under an ``Args:``
section.  Missing descriptions will raise a ``DocstringParsingException`` –
exactly the error seen in the previous run.  All docstrings below follow the
required Google-style convention (Args/Returns).
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers imported from the domain toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metrics,
    search_metric,
    list_available_years,
    retrieve_metric_value,
    get_effective_tax_rate,
    get_operating_cash_flow,
)

# ---------------------------------------------------------------------------
# smolagents tool wrappers – each provides a rich docstring
# ---------------------------------------------------------------------------


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return every metric name stored in the finance database.

    Args:
        None
    Returns:
        A list of metric names, sorted alphabetically (e.g. ``["Adjusted Effective Tax Rate", "EBITDA Margin"]``).
    """

    return list_metrics()


@_make_tool
def search_metric_tool(keyword: str) -> List[str]:
    """Find metric names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside metric names (case-insensitive).  Example: ``"tax rate"``.

    Returns:
        A list of matching metric names. If no names match, the list is empty.
    """

    return search_metric(keyword)


@_make_tool
def list_available_years_tool(metric_name: str) -> List[int]:
    """List the fiscal years for which ``metric_name`` has stored values.

    Args:
        metric_name: The **exact** metric name as stored in the database – for
            example, ``"Adjusted Effective Tax Rate"``.

    Returns:
        A sorted list of fiscal years (e.g. ``[2018, 2019]``).  If the metric
        has no stored values, an empty list is returned.
    """

    return list_available_years(metric_name)


@_make_tool
def retrieve_metric_value_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value for ``metric_name`` in a given ``year``.

    Args:
        metric_name: Exact metric name (must exist in the database).
        year: Fiscal year for which the value is requested (e.g. ``2019``).

    Returns:
        The numeric value stored in the database (e.g. ``19.4``).
    """

    return retrieve_metric_value(metric_name, year)


# ---------------------------------------------------------------------------
# Distractor / convenience wrappers – not required for the target question
# ---------------------------------------------------------------------------


@_make_tool
def get_effective_tax_rate_tool(year: int) -> float:
    """Return the company’s *effective* (NOT adjusted) tax rate for ``year``.

    Args:
        year: Fiscal year for which the effective tax rate is requested.

    Returns:
        Effective tax rate expressed as a simple ``float`` percentage (e.g. ``21.0``).
    """

    return get_effective_tax_rate(year)


@_make_tool
def get_operating_cash_flow_tool(year: int) -> float:
    """Return Operating Cash Flow (USD-millions) for ``year``.

    Args:
        year: Fiscal year (e.g. ``2018``).

    Returns:
        Operating Cash Flow expressed in millions of USD (e.g. ``2550.3``).
    """

    return get_operating_cash_flow(year)


# ---------------------------------------------------------------------------
# Public export – the list expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_metrics_tool,
    search_metric_tool,
    list_available_years_tool,
    retrieve_metric_value_tool,
    get_effective_tax_rate_tool,   # distractor
    get_operating_cash_flow_tool,  # distractor
]
