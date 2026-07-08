from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Wrap the public helpers defined in *tools_augmented.py* with the
`@_make_tool` decorator expected by HuggingFace **smolagents**.  The wrapped
functions are exposed through the list variable ``TOOLS`` which is imported
by *agent_runner.py*.

Each wrapper performs **no additional logic**—it simply delegates the call to
the underlying implementation while providing a schema-friendly docstring in
Google style.
"""

from typing import List

from smolagents.tools import tool as _make_tool

import tools_augmented as _t

###############################################################################
# Core discovery tools
###############################################################################


@_make_tool
def list_all_segment_names_tool() -> List[str]:
    """Return every segment name present in the synthetic database.

    Returns:
        A list containing the full names of all business segments ordered by
        their internal id.
    """

    return _t.list_all_segment_names()


@_make_tool
def get_segment_id_by_name_tool(partial_name: str) -> int:  # noqa: D401
    """Look up a segment id using part of its name.

    Args:
        partial_name: A case-insensitive substring expected to appear in the
            segment’s name (e.g. "enterprise mobility").

    Returns:
        The unique ``segment_id`` that matches *partial_name*.
    """

    return _t.get_segment_id_by_name(partial_name)


###############################################################################
# Financial retrieval tools
###############################################################################


@_make_tool
def get_segment_net_sales_tool(segment_id: int, year: int) -> float:  # noqa: D401
    """Retrieve a segment’s net sales for a given year.

    Args:
        segment_id: The numeric identifier of the business segment.
        year: Fiscal year (e.g. 2009).

    Returns:
        Net sales expressed in millions of USD.
    """

    return _t.get_segment_net_sales(segment_id, year)


@_make_tool
def get_segment_share_fraction_tool(segment_id: int, year: int) -> float:  # noqa: D401
    """Return what fraction of consolidated sales a segment represented.

    Args:
        segment_id: Numeric id of the segment.
        year: Fiscal year.

    Returns:
        The share as a decimal fraction (e.g. ``0.32`` for 32 %).
    """

    return _t.get_segment_share_fraction(segment_id, year)


###############################################################################
# Math helpers
###############################################################################


@_make_tool
def multiply_numbers_tool(a: float, b: float) -> float:
    """Multiply two numbers.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        The product ``a * b``.
    """

    return _t.multiply_numbers(a, b)


@_make_tool
def percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value.
        new_value: New value to compare against the baseline.

    Returns:
        Percentage change – positive for growth, negative for decline.
    """

    return _t.percentage_change(old_value, new_value)


@_make_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Add two numeric values.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        The sum ``a + b``.
    """

    return _t.add_numbers(a, b)


###############################################################################
# Additional / distractor tools
###############################################################################


@_make_tool
def get_consolidated_net_sales_tool(year: int) -> float:  # noqa: D401
    """Return consolidated net sales for a fiscal year.

    Args:
        year: Fiscal year (e.g. 2008).

    Returns:
        Consolidated net sales measured in millions of USD.
    """

    return _t.get_consolidated_net_sales(year)


@_make_tool
def get_quarterly_consolidated_net_sales_tool(year: int, quarter: str) -> float:  # noqa: D401
    """Retrieve consolidated sales for a specific quarter.

    Args:
        year: Fiscal year.
        quarter: One of ``"Q1"``, ``"Q2"``, ``"Q3"`` or ``"Q4"``.

    Returns:
        Net sales for the given quarter in millions of USD.
    """

    return _t.get_quarterly_consolidated_net_sales(year, quarter)


###############################################################################
# Public list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    list_all_segment_names_tool,
    get_segment_id_by_name_tool,
    get_segment_net_sales_tool,
    get_segment_share_fraction_tool,
    multiply_numbers_tool,
    percentage_change_tool,
    add_numbers_tool,
    get_consolidated_net_sales_tool,
    get_quarterly_consolidated_net_sales_tool,
]
