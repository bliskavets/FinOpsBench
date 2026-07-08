from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin shim that exposes the Python functions contained in
``tools_augmented.py`` as *smolagents* compatible tools.  The functions are
wrapped with the ``@tool`` decorator provided by the *smolagents* library and
then collected into the public ``TOOLS`` list that is imported by
``agent_runner.py``.

The functional coverage intentionally mirrors the full public surface of
``tools_augmented.py`` – *both* the handful of core utilities necessary to
solve the five-year-return task **and** several distraction / noise tools.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers (not decorated)                                    
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_indices,
    get_index_id,
    get_year_end_value,
    get_available_years_for_index,
    get_yearly_values_between,
    percentage_return,
    get_average_dividend,
    get_macro_indicator,
)

###############################################################################
# Wrap each helper with the smolagents `@tool` decorator                       #
###############################################################################

@_make_tool
def list_all_indices_tool() -> List[str]:
    """Return a list of every index name stored in the synthetic database.

    Returns:
        A list of human-readable index names (all lowercase strings).
    """
    return list_all_indices()


@_make_tool
def get_index_id_tool(index_name: str) -> int:
    """Translate a human-readable index name to its internal integer id.

    Args:
        index_name: The index name exactly as stored in the DB
            (case-insensitive).

    Returns:
        The primary-key identifier for the requested index.
    """
    return get_index_id(index_name)


@_make_tool
def get_year_end_value_tool(index_id: int, year: int) -> float:
    """Return the 31-Dec closing value for *index_id* in *year*.

    Args:
        index_id: Integer id obtained from ``get_index_id``.
        year: Calendar year of interest (e.g. 2015).

    Returns:
        The year-end cumulative-return value (float).
    """
    return get_year_end_value(index_id, year)


@_make_tool
def get_available_years_for_index_tool(index_id: int) -> List[int]:
    """List all calendar years for which data exists for the given index.

    Args:
        index_id: Integer id of the index.

    Returns:
        A sorted list of integer years.
    """
    return get_available_years_for_index(index_id)


@_make_tool
def get_yearly_values_between_tool(index_id: int, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping ``{year: value}`` for an inclusive range.

    Args:
        index_id: Integer id of the index.
        start_year: First year in the desired range (inclusive).
        end_year: Last year in the desired range (inclusive).

    Returns:
        A dictionary that maps each year in the range to its 31-Dec value.
    """
    return get_yearly_values_between(index_id, start_year, end_year)


@_make_tool
def percentage_return_tool(initial_value: float, final_value: float) -> str:
    """Compute the percentage change between two values formatted as ``#.##%``.

    Args:
        initial_value: Starting value (e.g. 100.0).
        final_value: Ending value (e.g. 164.15).

    Returns:
        A string representing the percentage return with two decimals and a
        trailing percent sign, e.g. ``"64.15%"``.
    """
    return percentage_return(initial_value, final_value)


# ---------------------------------------------------------------------------
# Distraction / decoy tools                                                   
# ---------------------------------------------------------------------------

@_make_tool
def get_average_dividend_tool(index_name: str, start_year: int, end_year: int) -> float:
    """Return the mean dividend for an index across a year range – likely noise.

    Args:
        index_name: Human-readable index name.
        start_year: First year of aggregation (inclusive).
        end_year: Last year of aggregation (inclusive).

    Returns:
        The average dividend amount over the specified period.
    """
    return get_average_dividend(index_name, start_year, end_year)


@_make_tool
def get_macro_indicator_tool(indicator_name: str, year: int) -> float:
    """Fetch the value of a macro-economic indicator (GDP, CPI, …). Mostly fluff.

    Args:
        indicator_name: Name of the macro indicator (case-insensitive).
        year: Calendar year.

    Returns:
        The numeric indicator value for the specified year.
    """
    return get_macro_indicator(indicator_name, year)


###############################################################################
# Public registry consumed by `agent_runner.py`                               #
###############################################################################

TOOLS = [
    # Core / task-relevant tools
    list_all_indices_tool,
    get_index_id_tool,
    get_year_end_value_tool,
    get_available_years_for_index_tool,
    get_yearly_values_between_tool,
    percentage_return_tool,
    # Noise tools (included for completeness)
    get_average_dividend_tool,
    get_macro_indicator_tool,
]

__all__ = ["TOOLS"]