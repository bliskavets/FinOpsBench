from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in *tools_augmented.py* as
smolagents-compatible tools so that *agent_runner.py* can import and use them.

Every function is wrapped with the ``@smolagents.tools.tool`` decorator.  The
wrapper docstrings follow the style expected by **smolagents** (i.e. they
contain an explicit *Args:* section) to avoid runtime parsing errors.
"""

###############################################################################
# Imports
###############################################################################
from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_hedge_ids_by_designation,
    list_years_with_valuations,
    aggregate_hedge_values,
    calculate_percentage_change,
    get_hedge_fair_value,
    get_hedge_metadata,
    list_all_designations,
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def list_hedge_ids_by_designation_tool(designation: str, active_only: bool = True) -> List[int]:
    """Return hedge IDs that match a given *designation*.

    Args:
        designation: Hedge designation such as "cash_flow", "fair_value", etc.
        active_only: If ``True`` (default) only hedges with *active* flag = 1
            are returned.  If ``False`` inactive hedges are included as well.

    Returns:
        A list of integer hedge IDs.
    """

    return list_hedge_ids_by_designation(designation, active_only)


@_make_tool
def list_years_with_valuations_tool(hedge_ids: List[int]) -> List[int]:
    """List all years for which any of the given hedges has a valuation.

    Args:
        hedge_ids: A list of hedge identifiers.

    Returns:
        Sorted list of distinct years (integers).
    """

    return list_years_with_valuations(hedge_ids)


@_make_tool
def aggregate_hedge_values_tool(hedge_ids: List[int], year: int) -> float:
    """Sum fair-value amounts across several hedges for a single year.

    Args:
        hedge_ids: List of hedge IDs to aggregate.
        year: Fiscal year (e.g., 2005).

    Returns:
        Aggregate fair value (USD millions) for the specified hedges/year.
    """

    return aggregate_hedge_values(hedge_ids, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: New numeric value to compare against *old_value*.
        decimals:  Number of decimal places to round to (default 1).

    Returns:
        Formatted percentage string such as "-5.2%".
    """

    return calculate_percentage_change(old_value, new_value, decimals)


# ---------------------------------------------------------------------------
# Supplementary / informational tools – These are not required for the core
# reasoning path but are exposed for completeness and potential inspection.
# ---------------------------------------------------------------------------

@_make_tool
def get_hedge_fair_value_tool(hedge_id: int, year: int) -> float:
    """Return the individual hedge fair-value for the specified year.

    Args:
        hedge_id: Numeric hedge identifier.
        year: Fiscal year.

    Returns:
        Fair value in USD millions.
    """

    return get_hedge_fair_value(hedge_id, year)


@_make_tool
def get_hedge_metadata_tool(hedge_id: int) -> Dict[str, Any]:
    """Fetch descriptive metadata for a hedge (*designation*, *name*, etc.).

    Args:
        hedge_id: Numeric hedge identifier.

    Returns:
        Dictionary with metadata fields.
    """

    return get_hedge_metadata(hedge_id)


@_make_tool
def list_all_designations_tool() -> List[str]:
    """Return all distinct hedge designations present in the database.

    Args:
    Returns:
        List of designation strings.
    """

    return list_all_designations()

###############################################################################
# Public TOOLS collection (imported by *agent_runner.py*)
###############################################################################

TOOLS = [
    list_hedge_ids_by_designation_tool,
    list_years_with_valuations_tool,
    aggregate_hedge_values_tool,
    calculate_percentage_change_tool,
    # supplementary
    get_hedge_fair_value_tool,
    get_hedge_metadata_tool,
    list_all_designations_tool,
]
