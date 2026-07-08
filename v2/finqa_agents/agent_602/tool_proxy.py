from __future__ import annotations

"""tool_proxy.py
=================
Expose wrapper functions around the helpers defined in ``tools_augmented.py``
and register them as *smolagents* tools via the ``@tool`` decorator.  The
external runner (``agent_runner.py``) simply imports the ``TOOLS`` list from
this module and feeds it to a ``ToolCallingAgent``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_last_n_fiscal_years,
    get_period_id_by_year,
    list_available_measure_types,
    get_measure_amount,
    convert_millions_to_billions,
    get_collateral_total_for_year,
    list_noise_measures_for_year,
)

###############################################################################
# Core tools – sufficient to solve the benchmark
###############################################################################


@_make_tool
def list_last_n_fiscal_years_tool(n: int = 4) -> List[int]:
    """Return the most recent *n* fiscal years stored in the database.

    Args:
        n: Number of fiscal years to retrieve (default ``4``).
    Returns:
        List of fiscal-year integers in **descending** order (e.g. ``[2010, 2009]``).
    """

    return list_last_n_fiscal_years(n)


@_make_tool
def get_period_id_by_year_tool(year: int) -> int:
    """Convert a fiscal year into the internal ``period_id`` used by the DB.

    Args:
        year: Fiscal year (e.g. ``2010``).
    Returns:
        The corresponding reporting-period identifier.
    """

    return get_period_id_by_year(year)


@_make_tool
def list_available_measure_types_tool() -> List[str]:
    """List all risk-measure names present in the database.

    Args:
    Returns:
        Sorted list of measure-type strings (e.g. ``["carrying_value", "gross_fair_value", …]``).
    """

    return list_available_measure_types()


@_make_tool
def get_measure_amount_tool(period_id: int, measure_type: str) -> int:
    """Fetch the monetary amount (in millions) for a given risk measure.

    Args:
        period_id: Identifier obtained via ``get_period_id_by_year_tool``.
        measure_type: Risk-measure name, e.g. ``"carrying_value"``.
    Returns:
        Amount expressed in *millions* of USD.
    """

    return get_measure_amount(period_id, measure_type)


@_make_tool
def convert_millions_to_billions_tool(value_millions: float) -> float:
    """Convert a monetary figure from **millions** to **billions** of dollars.

    Args:
        value_millions: Numeric value expressed in millions of USD.
    Returns:
        Same value converted to billions of USD (i.e. divided by ``1 000``).
    """

    return convert_millions_to_billions(value_millions)

###############################################################################
# Supplementary / distraction tools – *not* required for the optimal answer
###############################################################################


@_make_tool
def get_collateral_total_for_year_tool(year: int, direction: str = "received") -> int:
    """Return the total collateral flows (in millions) for a given fiscal year.

    Args:
        year: Fiscal year of interest.
        direction: Either ``"received"`` (default) or ``"posted"``.
    Returns:
        Aggregate collateral amount in millions for the specified direction.
    """

    return get_collateral_total_for_year(year, direction)


@_make_tool
def list_noise_measures_for_year_tool(year: int) -> List[Tuple[str, int]]:
    """Return all *non-carrying-value* risk measures for the supplied year.

    Args:
        year: Fiscal year to inspect.
    Returns:
        List of tuples ``(measure_name, amount_millions)`` representing noise data.
    """

    return list_noise_measures_for_year(year)

###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_last_n_fiscal_years_tool,
    get_period_id_by_year_tool,
    list_available_measure_types_tool,
    get_measure_amount_tool,
    convert_millions_to_billions_tool,
    # Distraction tools
    get_collateral_total_for_year_tool,
    list_noise_measures_for_year_tool,
]