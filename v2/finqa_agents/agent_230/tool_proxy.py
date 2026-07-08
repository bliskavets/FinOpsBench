from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers defined in *tools_augmented.py* as
*@tool*-decorated callables that a HuggingFace *smolagents* `ToolCallingAgent`
can invoke.  The wrapped functions are **identical in capability** to their
counterparts in *tools_augmented.py*; the only difference is the lightweight
wrapper that registers them with the agent framework.

The set of tools exported via the `TOOLS` list must match the public helper
functions declared in tools_augmented.__all__ so that agent_runner.py can rely
on a consistent interface.
"""

from typing import Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually do the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_oci_components,
    describe_oci_component,
    get_years_with_amounts,
    get_amount_for_component_year,
    get_all_amounts_for_component,
    get_max_amount_for_component,
    get_global_max_amount,
    get_average_amount_for_component,
)

################################################################################
# Wrapper helpers – each decorated with @_make_tool so *smolagents* can build
# JSON-schema definitions automatically.
################################################################################

@_make_tool
def list_oci_components_tool() -> List[str]:
    """Return a list of all OCI component names available in the dataset."""

    return list_oci_components()


@_make_tool
def describe_oci_component_tool(component_name: str) -> Optional[str]:
    """Return the textual description for a given OCI component.

    Args:
        component_name: Exact component name whose description is requested.
    Returns:
        The description string, or ``None`` if the component is unknown.
    """

    return describe_oci_component(component_name)


@_make_tool
def get_years_with_amounts_tool(component_name: str) -> List[int]:
    """Return a sorted list of fiscal years that have data for *component_name*.

    Args:
        component_name: Name of the OCI component to query.
    Returns:
        List of fiscal years (e.g. ``[2005, 2006, 2007]``).
    """

    return get_years_with_amounts(component_name)


@_make_tool
def get_amount_for_component_year_tool(component_name: str, year: int) -> Optional[int]:
    """Return the amount (in millions) recorded for *component_name* in *year*.

    Args:
        component_name: Name of the OCI component.
        year: Fiscal year (e.g., 2008).
    Returns:
        The recorded amount expressed in millions, or ``None`` if no record exists.
    """

    return get_amount_for_component_year(component_name, year)


@_make_tool
def get_all_amounts_for_component_tool(component_name: str) -> Dict[int, int]:
    """Return a mapping ``{year: amount_in_millions}`` for *component_name*.

    Args:
        component_name: Name of the OCI component.
    Returns:
        Dictionary mapping fiscal year to amount.
    """

    return get_all_amounts_for_component(component_name)


@_make_tool
def get_max_amount_for_component_tool(component_name: str) -> Optional[Tuple[int, int]]:
    """Return ``(max_amount, year)`` representing the greatest amount recorded
    for *component_name*.

    Args:
        component_name: Name of the OCI component.
    Returns:
        Tuple ``(amount_in_millions, year)`` or ``None`` if no data exist.
    """

    return get_max_amount_for_component(component_name)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal reasoning
# path, but provided to mirror the full tools_augmented.__all__ list.
# ---------------------------------------------------------------------------

@_make_tool
def get_global_max_amount_tool() -> Tuple[str, int, int]:
    """Return ``(component_name, amount, year)`` representing the single
    *largest* OCI amount in the entire database across all components."""

    return get_global_max_amount()


@_make_tool
def get_average_amount_for_component_tool(component_name: str) -> Optional[float]:
    """Return the arithmetic average amount (in millions) for *component_name*.

    Args:
        component_name: Name of the OCI component.
    Returns:
        Average amount as a float, or ``None`` if the component has no data.
    """

    return get_average_amount_for_component(component_name)


# ---------------------------------------------------------------------------
# Export list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_oci_components_tool,
    describe_oci_component_tool,
    get_years_with_amounts_tool,
    get_amount_for_component_year_tool,
    get_all_amounts_for_component_tool,
    get_max_amount_for_component_tool,
    get_global_max_amount_tool,
    get_average_amount_for_component_tool,
]
