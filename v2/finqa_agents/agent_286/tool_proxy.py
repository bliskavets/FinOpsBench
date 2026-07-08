from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every public helper in *tools_augmented.py* as a smolagents **Tool** so
that `agent_runner.py` can instantiate a `ToolCallingAgent` without needing any
knowledge of the underlying implementation.

The only subtle requirement is that *smolagents* parses the **docstring** of
any decorated function in order to construct a JSON schema for the tool.  That
means every parameter appearing in the function signature **must** have a
corresponding description inside an ``Args:`` section of the docstring.  The
initial draft of this file omitted some of those per-argument descriptions,
which caused a ``DocstringParsingException`` at import time.  The docstrings
below have therefore been expanded so that *all* parameters are documented.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the augmented toolkit                   
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_division_id_by_name,
    list_all_divisions,
    get_expense_components,
    get_specific_expense,
    list_sensitivity_scenarios,
    get_sensitivity_impact,
    get_one_cent_price_increase_impact,
    get_total_expense_across_divisions,
    calculate_percentage,
)

###############################################################################
#                           smolagents tool wrappers                          #
###############################################################################

@_make_tool
def get_division_id_by_name_tool(name: str) -> int:  # noqa: D401
    """Return the numeric identifier associated with a business division.

    Args:
        name: The division name, e.g. ``"mainline"`` or ``"regional"``.

    Returns:
        The integer ``division_id`` that uniquely identifies the division in
        the database.
    """
    return get_division_id_by_name(name)


@_make_tool
def list_all_divisions_tool() -> List[str]:  # noqa: D401
    """List the names of **all** divisions present in the database.

    Args:
        None

    Returns:
        A list of division names sorted alphabetically.
    """
    return list_all_divisions()


@_make_tool
def get_expense_components_tool(  # noqa: D401
    division_id: int, fiscal_year: int
) -> List[Tuple[str, float]]:
    """Return every expense component for a given division and year.

    Args:
        division_id: The internal numeric identifier of the division whose
            expenses are required.
        fiscal_year: The calendar year for which expenses should be pulled
            (e.g. ``2015``).

    Returns:
        A list where each element is a tuple of the form
        ``(component_name, amount_musd)``.  *amount_musd* is expressed in
        **millions of U.S. dollars**.
    """
    return get_expense_components(division_id, fiscal_year)


@_make_tool
def get_specific_expense_tool(  # noqa: D401
    division_id: int, fiscal_year: int, component: str
) -> float:
    """Return the amount of *one* expense component.

    Args:
        division_id: Numeric identifier of the division.
        fiscal_year: Year for which the expense is requested.
        component: Component label, e.g. ``"fuel"`` or ``"labour"``.

    Returns:
        The expense value in millions of USD.
    """
    return get_specific_expense(division_id, fiscal_year, component)


@_make_tool
def list_sensitivity_scenarios_tool(  # noqa: D401
    fiscal_year: int, name_filter: Optional[str] = None
) -> List[Tuple[int, str]]:
    """List available *what-if* or sensitivity scenarios for a year.

    Args:
        fiscal_year: Year whose scenarios are of interest.
        name_filter: Optional **case-insensitive** substring that the scenario
            name must contain to be included.  If omitted, all scenarios for
            the year are returned.

    Returns:
        A list of tuples ``(scenario_id, scenario_name)``.
    """
    return list_sensitivity_scenarios(fiscal_year, name_filter)


@_make_tool
def get_sensitivity_impact_tool(scenario_id: int, unit: str) -> float:  # noqa: D401
    """Return the monetary impact for a given scenario & reporting unit.

    Args:
        scenario_id: Identifier obtained from
            :pyfunc:`list_sensitivity_scenarios_tool`.
        unit: Exact text of the measurement unit stored in the DB, e.g.
            ``"1 cent/gal"`` or ``"1%"``.

    Returns:
        The impact, expressed in millions of U.S. dollars.
    """
    return get_sensitivity_impact(scenario_id, unit)


@_make_tool
def get_one_cent_price_increase_impact_tool(fiscal_year: int) -> float:  # noqa: D401
    """Directly obtain the +1-cent/gal jet-fuel price impact for a year.

    Args:
        fiscal_year: The year for which the sensitivity figure is needed.

    Returns:
        Incremental fuel expense in millions of USD corresponding to a
        one-cent-per-gallon price increase.
    """
    return get_one_cent_price_increase_impact(fiscal_year)


@_make_tool
def get_total_expense_across_divisions_tool(year: int, component: str) -> float:  # noqa: D401
    """Aggregate an expense component across **all** divisions (distractor).

    Args:
        year: Calendar year over which to perform the aggregation.
        component: Component label, such as ``"fuel"`` or ``"labour"``.

    Returns:
        The summed amount in millions of U.S. dollars.
    """
    return get_total_expense_across_divisions(year, component)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> float:  # noqa: D401
    """Compute a percentage using ``part / whole × 100``.

    Args:
        part: Numerator value.
        whole: Denominator value.
        precision: Number of decimal places to round the result to.  Defaults
            to ``2`` which is suitable for a **\*.2f%** display format.

    Returns:
        The calculated percentage, already rounded to *precision* decimals.
    """
    return calculate_percentage(part, whole, precision)

###############################################################################
# Public list of tools consumed by `agent_runner.py`                          #
###############################################################################

TOOLS = [
    get_division_id_by_name_tool,
    list_all_divisions_tool,
    get_expense_components_tool,
    get_specific_expense_tool,
    list_sensitivity_scenarios_tool,
    get_sensitivity_impact_tool,
    get_one_cent_price_increase_impact_tool,
    get_total_expense_across_divisions_tool,
    calculate_percentage_tool,
]