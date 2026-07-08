from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the helper functions defined in ``tools_augmented.py`` as
*smolagents* Tools so that ``agent_runner.py`` can import the list `TOOLS`
without any additional plumbing.

The *only* requirement imposed by smolagents is that every wrapped
function has a well-structured docstring – each **parameter** mentioned in
the signature must be documented in an ``Args:`` section.  Failing to do
so causes the JSON-schema autogeneration to raise an exception (see the
traceback for ``compute_percentage_tool``).  We therefore include full
``Args`` / ``Returns`` sections for every tool below.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_segment_id,
    get_region_id,
    get_fiscal_year_id,
    get_sales_raw,
    normalize_sales_to_billions,
    compute_percentage,
    list_segments,
    get_total_sales_for_region,
    get_random_motivational_quote,
)

###############################################################################
# Core tools – required for the optimal reasoning path
###############################################################################


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a business *segment*.

    Args:
        segment_name: Exact textual name of the segment (e.g. "Industrial Packaging").

    Returns:
        Integer ID that uniquely identifies the requested segment inside the DB.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_region_id_tool(region_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a geographic *region*.

    Args:
        region_name: Region name (e.g. "North America", "Global").

    Returns:
        Integer ID for the specified region.
    """

    return get_region_id(region_name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:  # noqa: D401
    """Return the internal identifier for a fiscal *year*.

    Args:
        year: Four-digit fiscal year (e.g. 2011).

    Returns:
        Integer ID for the fiscal year.
    """

    return get_fiscal_year_id(year)


@_make_tool
def get_sales_raw_tool(segment_id: int, region_id: int, fiscal_year_id: int) -> List[float]:  # noqa: D401
    """Fetch the *raw* sales record for the given keys.

    Args:
        segment_id: ID obtained via ``get_segment_id_tool``.
        region_id:  ID obtained via ``get_region_id_tool``.
        fiscal_year_id: ID obtained via ``get_fiscal_year_id_tool``.

    Returns:
        Two-element list ``[amount, unit_multiplier]`` where:
            • *amount* – numeric value stored in the DB;
            • *unit_multiplier* – factor needed to convert *amount* to billions.
        A list (rather than a tuple) is used to ensure JSON serialisability.
    """

    amount, unit = get_sales_raw(segment_id, region_id, fiscal_year_id)
    return [amount, unit]


@_make_tool
def normalize_sales_to_billions_tool(amount: float, unit_multiplier: int) -> float:  # noqa: D401
    """Convert a raw sales amount to **billions of USD**.

    Args:
        amount: Numeric amount retrieved from the database.
        unit_multiplier: Scale factor that indicates the current unit of
            *amount* (``1`` → billions already, ``1_000`` → millions).

    Returns:
        The sales amount expressed in billions of USD.
    """

    return normalize_sales_to_billions(amount, unit_multiplier)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> int:  # noqa: D401
    """Compute what percentage *part* represents of *whole* (rounded).

    Args:
        part:  Numerator value – the subset or component figure.
        whole: Denominator value – the total or reference figure. **Must not
            be zero**.

    Returns:
        Integer percentage (nearest whole number) showing how large *part* is
        relative to *whole*.
    """

    return compute_percentage(part, whole)

###############################################################################
# Supplementary / exploratory tools – not essential for the benchmark answer
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:  # noqa: D401
    """Return the list of all segment names present in the database.

    Args:
        None

    Returns:
        List of segment names (strings) in alphabetical order.
    """

    return list_segments()


@_make_tool
def get_total_sales_for_region_tool(region_name: str, year: int) -> float:  # noqa: D401
    """Return combined sales for *all* segments in a region & year (billions).

    Args:
        region_name: Geographic region (e.g. "Europe").
        year: Fiscal year (e.g. 2020).

    Returns:
        Total sales across all segments for the specified region and year,
        expressed in billions of USD.
    """

    return get_total_sales_for_region(region_name, year)


@_make_tool
def get_random_motivational_quote_tool() -> str:  # noqa: D401
    """Return a random motivational quote (purely for fun).

    Args:
        None

    Returns:
        A short inspirational quote string.
    """

    return get_random_motivational_quote()

###############################################################################
# Public export expected by ``agent_runner.py``
###############################################################################

TOOLS = [
    # Core tools
    get_segment_id_tool,
    get_region_id_tool,
    get_fiscal_year_id_tool,
    get_sales_raw_tool,
    normalize_sales_to_billions_tool,
    compute_percentage_tool,
    # Extras / decoys
    list_segments_tool,
    get_total_sales_for_region_tool,
    get_random_motivational_quote_tool,
]