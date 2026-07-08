from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module bridges the *domain helpers* implemented in ``tools_augmented.py``
with HuggingFace's *smolagents* library so that external scripts (e.g.
``agent_runner.py``) can import a ready-made list of tool objects via the
``TOOLS`` variable.

Each wrapper is decorated with ``@_make_tool`` which converts the plain
function into a *smolagents* compatible ``Tool`` instance whose signature and
JSON schema are inferred from the docstring.  The wrappers are very thin –
they simply pass through to the underlying helper in ``tools_augmented``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_component_id,
    get_year_end_balance,
    get_oci_change,
    list_all_component_names,
    get_average_balance_for_year,
    search_components,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################

@_make_tool
def find_component_id_tool(component_name: str) -> int:  # noqa: D401
    """Return the numeric *id* of an OCI component.

    Args:
        component_name: Full (case-insensitive) name of the component – e.g.
            "accumulated other comprehensive income".
    Returns:
        Primary-key identifier of the component inside table ``oci_components``.
    """
    return find_component_id(component_name)


@_make_tool
def get_year_end_balance_tool(component_id: int, year: int) -> float:
    """Fetch the 31-December balance (in millions of USD) for a component.

    Args:
        component_id: Numeric id obtained from :pyfunc:`find_component_id_tool`.
        year: Fiscal year whose year-end balance is required (e.g. ``2007``).
    Returns:
        Year-end balance expressed in *millions* of USD.
    """
    return get_year_end_balance(component_id, year)


@_make_tool
def get_oci_change_tool(component_id: int, year: int) -> float:
    """Return the OCI recognised *during* a given year for a component.

    Args:
        component_id: Numeric id obtained from :pyfunc:`find_component_id_tool`.
        year: Fiscal year of interest (e.g. ``2007``).
    Returns:
        OCI change (millions of USD) recognised during the supplied year.
    """
    return get_oci_change(component_id, year)


# --------------------------- supplementary tools --------------------------- #

@_make_tool
def list_all_component_names_tool() -> List[str]:
    """List every OCI component stored in the database.

    Returns:
        Alphabetically-sorted list of component names.
    """
    return list_all_component_names()


@_make_tool
def get_average_balance_for_year_tool(year: int) -> float:
    """Compute the *average* balance across all components for a year.

    Args:
        year: Fiscal year (e.g. ``2007``).
    Returns:
        Average balance (millions of USD) across all components in that year.
    """
    return get_average_balance_for_year(year)


@_make_tool
def search_components_tool(keyword: str) -> List[str]:
    """Search component names that contain a keyword (case-insensitive).

    Args:
        keyword: Sub-string to look for inside component names.
    Returns:
        List of matching component names.
    """
    return search_components(keyword)

###############################################################################
#                                    TOOLS                                   #
###############################################################################

TOOLS = [
    find_component_id_tool,
    get_year_end_balance_tool,
    get_oci_change_tool,
    list_all_component_names_tool,
    get_average_balance_for_year_tool,
    search_components_tool,
]
