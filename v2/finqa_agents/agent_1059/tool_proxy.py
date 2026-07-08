from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the domain-specific Python call-ables (wrapped with
`@smolagents.tools.tool`) that a *smolagents* `ToolCallingAgent` can invoke.

The wrappers simply forward to the corresponding low-level helpers defined in
`tools_augmented.py`.  They include fully-specified docstrings because
*smolagents* validates that every parameter appearing in the function
signature is documented.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# Low-level helpers -----------------------------------------------------------
from tools_augmented import (
    search_property_types as _search_property_types,
    list_available_years as _list_available_years,
    list_available_metrics as _list_available_metrics,
    get_metric_value as _get_metric_value,
    get_random_financial_fact as _get_random_financial_fact,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################


@_make_tool
def search_property_types_tool(keyword: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Search property-type names for a keyword.

    Args:
        keyword: Sub-string to match (case-insensitive) against the *name* field
            in the *property_types* table.

    Returns:
        A list of dictionaries – each containing keys ``id``, ``name`` and
        ``region`` – for every property type whose *name* contains the supplied
        **keyword**.
    """

    return _search_property_types(keyword)


@_make_tool
def list_available_years_tool(property_type_id: int) -> List[int]:  # noqa: D401
    """List fiscal years that have data for a property type.

    Args:
        property_type_id: Numeric identifier of the property type (obtainable
            from ``search_property_types_tool``).

    Returns:
        An ordered list of integers representing fiscal years for which *any*
        metrics exist for the given **property_type_id**.
    """

    return _list_available_years(property_type_id)


@_make_tool
def list_available_metrics_tool(property_type_id: int, year: int) -> List[str]:  # noqa: D401
    """Enumerate metric names stored for a property type in a given year.

    Args:
        property_type_id: Numeric identifier of the property type.
        year: Fiscal year of interest (e.g. 2017).

    Returns:
        List of metric strings – for example ``["pct_total_noi", "property_count"]`` –
        that are available for the (**property_type_id**, **year**) combination.
    """

    return _list_available_metrics(property_type_id, year)


@_make_tool
def get_metric_value_tool(property_type_id: int, year: int, metric: str) -> float:  # noqa: D401
    """Retrieve the numeric value of a specific metric.

    Args:
        property_type_id: Numeric identifier of the property type.
        year: Fiscal year to query.
        metric: Name of the metric (e.g. ``"pct_total_noi"``).

    Returns:
        Floating-point value representing the requested metric.  For example,
        if *metric* is ``"pct_total_noi"`` the function might return ``17.2``.
    """

    return _get_metric_value(property_type_id, year, metric)


@_make_tool
def get_random_financial_fact_tool() -> str:  # noqa: D401
    """Return an arbitrary (possibly irrelevant) financial fact.

    Args:
        None

    Returns:
        A human-readable sentence containing a random fact drawn from the
        database.  This tool exists mainly to add noise and is *not* required
        for solving the core question.
    """

    return _get_random_financial_fact()


###############################################################################
#                                Public list                                  #
###############################################################################

TOOLS = [
    search_property_types_tool,
    list_available_years_tool,
    list_available_metrics_tool,
    get_metric_value_tool,
    get_random_financial_fact_tool,  # decoy / distraction
]
