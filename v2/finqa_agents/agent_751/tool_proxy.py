from __future__ import annotations

"""tool_proxy.py

This module re-exports the public helpers defined in ``tools_augmented.py``
as *smolagents* tools so that they can be consumed by ``agent_runner.py``
(or any other script that relies on the HuggingFace *smolagents* tooling).

Every function is wrapped with ``@_make_tool`` and its docstring follows the
style expected by *smolagents* – i.e. every argument is explicitly documented
under an ``Args:`` section and the return value is described under a
``Returns:`` section.  This avoids the ``DocstringParsingException`` that was
triggered previously.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_years_with_reserve_data,
    get_components_for_year,
    is_component_included_in_gross,
    compute_sum,
    calculate_percentage_change,
    # --- distractors -------------------------------------------------------
    get_inflation_rate,
    get_gdp_value,
    get_reinsurance_receivable,
)

###############################################################################
# Core reserve-analysis tools
###############################################################################


@_make_tool
def list_years_with_reserve_data_tool() -> List[int]:
    """Return every calendar year for which reserve-component data exists.

    Args:
        None

    Returns:
        List[int]: A sorted list such as ``[2010, 2011, 2012, 2013]``.
    """

    return list_years_with_reserve_data()


@_make_tool
def get_components_for_year_tool(year: int) -> List[Tuple[str, float]]:  # noqa: D401
    """Retrieve all reserve-component amounts for the specified year.

    Args:
        year (int): Calendar year of interest (e.g. ``2012``).

    Returns:
        List[Tuple[str, float]]: A list of ``(component_code, amount)`` pairs
        expressed in *millions* of USD.
    """

    return get_components_for_year(year)


@_make_tool
def is_component_included_in_gross_tool(component_code: str) -> bool:  # noqa: D401
    """Indicate whether a component contributes to *gross* reserves.

    Args:
        component_code (str): Abbreviated code such as ``"IBNR"`` or
            ``"CEDING_CASE"``.

    Returns:
        bool: ``True`` if the component is included in gross reserves,
        otherwise ``False``.
    """

    return is_component_included_in_gross(component_code)


@_make_tool
def compute_sum_tool(values: List[float]) -> float:  # noqa: D401
    """Return the arithmetic sum of the supplied numeric values.

    Args:
        values (List[float]): A collection of numbers to be added.

    Returns:
        float: The sum of the numbers provided in *values*.
    """

    return compute_sum(values)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Calculate the percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): The more recent value (numerator).
        old_value (float): The prior value (denominator).

    Returns:
        float: Percentage change expressed as ``(new − old) / old × 100``.  A
        negative result indicates a decline.
    """

    return calculate_percentage_change(new_value, old_value)

###############################################################################
# Supplementary (distractor) tools – not required for the optimal reasoning
###############################################################################


@_make_tool
def get_inflation_rate_tool(year: int) -> float:  # noqa: D401
    """Return a synthetic year-end inflation rate for the specified year.

    Args:
        year (int): Calendar year to query.

    Returns:
        float: Inflation rate expressed in percent.
    """

    return get_inflation_rate(year)


@_make_tool
def get_gdp_value_tool(year: int) -> float:  # noqa: D401
    """Return a synthetic GDP value (billions USD) for the specified year.

    Args:
        year (int): Calendar year to query.

    Returns:
        float: GDP value in billions of USD.
    """

    return get_gdp_value(year)


@_make_tool
def get_reinsurance_receivable_tool(year: int) -> float:  # noqa: D401
    """Return the reinsurance-receivable amount for the given year.

    Args:
        year (int): Calendar year to query.

    Returns:
        float: Reinsurance receivable expressed in millions of USD (usually a
        negative number).
    """

    return get_reinsurance_receivable(year)

###############################################################################
# Aggregate all tool callables expected by agent_runner.py
###############################################################################

TOOLS = [
    list_years_with_reserve_data_tool,
    get_components_for_year_tool,
    is_component_included_in_gross_tool,
    compute_sum_tool,
    calculate_percentage_change_tool,
    # --- distractors -------------------------------------------------------
    get_inflation_rate_tool,
    get_gdp_value_tool,
    get_reinsurance_receivable_tool,
]