from __future__ import annotations

"""
A thin *adapter* layer that exposes the helper-functions defined in
`tools_augmented.py` as JSON-schema aware *smolagents* tools.  Each wrapper
is decorated with `@_make_tool`, provides a Google-style docstring (so
`smolagents` can auto-derive argument/return schemas) and simply delegates
its work to the underlying domain function.

The list `TOOLS` is what `agent_runner.py` expects to import and pass to the
`ToolCallingAgent`.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    resolve_year_for_query,
    get_year_id,
    get_obligation_header_id,
    get_breakdown_components,
    sum_amounts,
    list_obligation_types,
    get_operating_lease_total,
    calculate_percentage,
)

###############################################################################
#                                 Wrappers                                   #
###############################################################################


@_make_tool
def resolve_year_for_query_tool(year_input: int) -> int:  # noqa: D401
    """Resolve a possibly mistyped calendar year.

    Args:
        year_input: The year value as extracted from the question (e.g. ``2107``).

    Returns:
        A valid calendar year present in the database (e.g. ``2017``).
    """
    return resolve_year_for_query(year_input)


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Translate a calendar year (e.g. 2017) into its internal primary-key.

    Args:
        calendar_year: Canonical calendar year returned by
            ``resolve_year_for_query_tool``.

    Returns:
        Integer ``Years.id`` surrogate key used inside the SQLite database.
    """
    return get_year_id(calendar_year)


@_make_tool
def get_obligation_header_id_tool(year_id: int, obligation_type_name: str) -> int:
    """Return the ObligationsHeader.id for a given year/type pair.

    Args:
        year_id: Primary-key from the ``Years`` table.
        obligation_type_name: Exact obligation-type string
            (e.g. ``"Financing Obligation"``).

    Returns:
        Primary-key from the ``ObligationsHeader`` table.
    """
    return get_obligation_header_id(year_id, obligation_type_name)


@_make_tool
def get_breakdown_components_tool(
    header_id: int, desired_components: Optional[List[str]] = None
) -> Dict[str, float]:
    """Fetch component amounts (in millions) for a given obligation header.

    Args:
        header_id: Primary-key from ``ObligationsHeader``.
        desired_components: Optional list of component-type strings to
            filter by (e.g. ``["short_term", "long_term"]``).  If *None*, all
            components are returned.

    Returns:
        Mapping ``{component_type: amount_million}``.
    """
    comps = get_breakdown_components(
        header_id,
        None if desired_components is None else tuple(desired_components),
    )
    return comps


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the rounded sum (two decimals) of supplied amounts.

    Args:
        amounts: List of numeric values (floats/ints) expressed in millions
            of USD.

    Returns:
        ``sum(amounts)`` rounded to two decimal places.
    """
    return sum_amounts(amounts)

###############################################################################
#                     Supplementary / distraction tools                      #
###############################################################################


@_make_tool
def list_obligation_types_tool() -> List[str]:
    """List all obligation-type names present in the database.

    Returns:
        A list of obligation-type strings.
    """
    return list_obligation_types()


@_make_tool
def get_operating_lease_total_tool(year: int) -> float:
    """Retrieve total *Operating Lease* amount for a given calendar year.

    Args:
        year: Calendar year of interest (e.g. ``2017``).

    Returns:
        Total operating-lease payment expressed in millions of USD.
    """
    return get_operating_lease_total(year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> float:
    """Calculate ``(part / whole) × 100``.

    Args:
        part: Numerator value.
        whole: Denominator value (**must be non-zero**).

    Returns:
        Percentage rounded to two decimal places.
    """
    return calculate_percentage(part, whole)

###############################################################################
#                       Public list consumed by agent_runner                 #
###############################################################################

TOOLS = [
    resolve_year_for_query_tool,
    get_year_id_tool,
    get_obligation_header_id_tool,
    get_breakdown_components_tool,
    sum_amounts_tool,
    # — Extra (potential distraction) tools —
    list_obligation_types_tool,
    get_operating_lease_total_tool,
    calculate_percentage_tool,
]
