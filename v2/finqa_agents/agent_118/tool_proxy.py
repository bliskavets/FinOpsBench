from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helpers in ``tools_augmented.py`` as *smolagents* compliant tools.

Every callable is decorated with ``@smolagents.tools.tool`` so that
*smolagents* can derive a JSON schema automatically.  In order for the schema
parser to succeed *each* parameter mentioned in the function signature **must
also be documented explicitly inside the docstring**.  (If a parameter is
missing a description the library raises ``DocstringParsingException`` – this
is what happened in the previous, faulty version.)

All wrapped functions are gathered in the public list ``TOOLS`` which is what
``agent_runner.py`` imports and forwards to ``ToolCallingAgent``.
"""

from typing import List, TypedDict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_credit_spread_snapshots_for_year,
    filter_parallel_eoy_snapshots,
    extract_single_sensitivity,
    calculate_percentage_change,
    average_vix_for_year,
    list_available_years,
)

###############################################################################
# Typed helper – improves the generated JSON schema
###############################################################################


class SnapshotDict(TypedDict):
    """Typed representation of one credit-spread sensitivity snapshot."""

    snapshot_date: str  # ISO-8601 date string, e.g. "2009-12-31"
    tenor_months: int  # 0 ⇒ full-curve parallel shift
    sensitivity_musd: float  # impact on revenue (millions of USD)


###############################################################################
# Wrapped tools (each with complete Args / Returns sections)
###############################################################################


@_make_tool
def list_credit_spread_snapshots_for_year_tool(year: int) -> List[SnapshotDict]:  # type: ignore[type-var]
    """Return **all** credit-spread sensitivity snapshots for a calendar year.

    Args:
        year: The calendar year of interest (e.g. ``2008``).

    Returns:
        A list of snapshot dictionaries.  Each dictionary contains the keys
        ``snapshot_date``, ``tenor_months`` and ``sensitivity_musd``.
    """

    return list_credit_spread_snapshots_for_year(year)  # type: ignore[return-value]


@_make_tool
def filter_parallel_eoy_snapshots_tool(snapshot_list: List[SnapshotDict]) -> List[SnapshotDict]:
    """Keep only **parallel-shift end-of-year** rows from *snapshot_list*.

    Args:
        snapshot_list: Raw snapshot rows obtained from
            ``list_credit_spread_snapshots_for_year_tool``.

    Returns:
        A new list that contains only those snapshots where ``tenor_months`` is
        ``0`` **and** ``snapshot_date`` ends with ``"-12-31"``.
    """

    return filter_parallel_eoy_snapshots(snapshot_list)  # type: ignore[arg-type]


@_make_tool
def extract_single_sensitivity_tool(snapshot_list: List[SnapshotDict]) -> float:
    """Extract the unique ``sensitivity_musd`` value from *snapshot_list*.

    Args:
        snapshot_list: A list that **must contain exactly one** element – for
            example the result of ``filter_parallel_eoy_snapshots_tool``.

    Returns:
        The ``sensitivity_musd`` value (float).
    """

    return extract_single_sensitivity(snapshot_list)  # type: ignore[arg-type]


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change between two values.

    Args:
        old_value: The reference (denominator) value.
        new_value: The new (numerator) value.

    Returns:
        The percentage change ``((new − old) / old) * 100`` rounded to one
        decimal place.
    """

    return calculate_percentage_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Distraction / auxiliary tools – not required for the optimal reasoning path
# ---------------------------------------------------------------------------


@_make_tool
def average_vix_for_year_tool(year: int) -> float:
    """Return the average daily VIX close for a given year.

    Args:
        year: Calendar year (e.g. ``2009``).

    Returns:
        Average VIX level (rounded to two decimals).
    """

    return average_vix_for_year(year)


@_make_tool
def list_available_years_tool() -> List[int]:
    """List all calendar years that have at least one credit-spread snapshot.

    Returns:
        Sorted list of calendar years.
    """

    return list_available_years()


###############################################################################
# Registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    # Core tools
    list_credit_spread_snapshots_for_year_tool,
    filter_parallel_eoy_snapshots_tool,
    extract_single_sensitivity_tool,
    calculate_percentage_change_tool,
    # Distractions
    average_vix_for_year_tool,
    list_available_years_tool,
]
