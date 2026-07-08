from __future__ import annotations

"""Tool-proxy layer that bridges *tools_augmented.py* with HuggingFace’s
`smolagents` library.

The runner script (``agent_runner.py``) expects a module-level variable
``TOOLS`` that is **a list of callables** decorated with
``@smolagents.tools.tool``.  Each callable must have a complete docstring so
that *smolagents* can auto-generate a JSON schema for the arguments.

The actual business logic already lives in ``tools_augmented.py`` – all we do
here is import those helper functions, wrap them, and expose them to the
agent.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions (NOT decorated)
# ---------------------------------------------------------------------------
from tools_augmented import (  # isort: skip
    get_all_components_for_year,
    get_component_fair_value,
    get_random_decoy_metric,
    get_total_fair_value_summary,
    list_component_types,
    list_years_with_component_data,
)

###############################################################################
#                                Wrappers                                    #
###############################################################################


@_make_tool
def list_years_with_component_data_tool() -> List[int]:
    """Return the calendar years for which at least one RSU component exists.

    Returns:
        A list of years in ascending order, e.g. ``[2011, 2012, 2013]``.
    """

    return list_years_with_component_data()


@_make_tool
def list_component_types_tool() -> List[str]:
    """Return the recognised RSU component types stored in the database.

    Examples include ``service_only``, ``internal_performance`` and
    ``market``.

    Returns:
        A list of component type strings.
    """

    return list_component_types()


@_make_tool
def get_component_fair_value_tool(year: int, component_type: str) -> float:
    """Return the grant-date fair value (millions USD) for one component.

    Args:
        year: The calendar year of interest (e.g. ``2014``).
        component_type: One of the values returned by
            :pyfunc:`list_component_types_tool`, such as ``"service_only"``.

    Returns:
        Fair value expressed in *millions* of USD.
    """

    return get_component_fair_value(year, component_type)


@_make_tool
def get_all_components_for_year_tool(year: int) -> Dict[str, float]:
    """Return a mapping of *all* component-level values for a given year.

    Args:
        year: Calendar year (e.g. ``2015``).

    Returns:
        ``{component_type: fair_value}`` with values in millions USD.  If the
        year does not exist, an empty dict is returned.
    """

    return get_all_components_for_year(year)


@_make_tool
def get_total_fair_value_summary_tool(year: int) -> float:
    """Return the pre-computed total fair value for the specified year.

    Some years intentionally *lack* a summary forcing the caller to aggregate
    components manually.  In such cases this function raises ``ValueError``.

    Args:
        year: Calendar year whose summary value is requested.

    Returns:
        Total fair value (millions USD) for RSUs that vested in that year.
    """

    return get_total_fair_value_summary(year)


@_make_tool
def get_random_decoy_metric_tool(year: int) -> float:
    """Return an irrelevant – but deterministic – metric for the year.

    This serves only to increase the agent’s action space and is **not**
    needed to answer the target question.

    Args:
        year: Calendar year.

    Returns:
        A pseudo-random float value.
    """

    return get_random_decoy_metric(year)


###############################################################################
#                        List exported to the runner                         #
###############################################################################

TOOLS = [
    list_years_with_component_data_tool,
    list_component_types_tool,
    get_component_fair_value_tool,
    get_all_components_for_year_tool,
    get_total_fair_value_summary_tool,
    get_random_decoy_metric_tool,
]
