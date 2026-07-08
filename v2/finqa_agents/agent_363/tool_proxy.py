from __future__ import annotations

"""tool_proxy.py

This module exposes the underlying helper functions in *tools_augmented.py* as
smolagents-compatible tools.  Each function is wrapped with the
`@smolagents.tools.tool` decorator so that the agent defined in *agent_runner.py*
can discover and invoke them.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *real* helper functions that do the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_oci_components_for_year as _list_oci_components_for_year,
    get_component_oci_value as _get_component_oci_value,
    compute_total_oci_for_year as _compute_total_oci_for_year,
    compute_difference as _compute_difference,
    compute_percentage_change as _compute_percentage_change,
    list_revenue_regions as _list_revenue_regions,  # distractor
    get_revenue_for_region as _get_revenue_for_region,  # distractor
)

# ---------------------------------------------------------------------------
# Wrappers registered as smolagents *Tool* objects
# ---------------------------------------------------------------------------


@_make_tool
def list_oci_components_for_year_tool(fiscal_year: int) -> List[str]:
    """Return the names of all accumulated-OCI components stored for a year.

    Args:
        fiscal_year: Fiscal year for which the components should be listed (e.g., 2005).

    Returns:
        A list of component names such as
        ``['foreign_currency_translation', 'pension_and_postretirement']``.
    """

    return _list_oci_components_for_year(fiscal_year)


@_make_tool
def get_component_oci_value_tool(fiscal_year: int, component: str) -> float:
    """Retrieve the accumulated-OCI amount for a single component.

    Args:
        fiscal_year: Fiscal year for the desired data (e.g., 2006).
        component:   Name of the OCI component (e.g., ``'financial_derivatives'``).

    Returns:
        The component's accumulated OCI value expressed in millions of USD.
    """

    return _get_component_oci_value(fiscal_year, component)


@_make_tool
def compute_total_oci_for_year_tool(fiscal_year: int) -> float:
    """Sum all OCI components for a fiscal year and return the total.

    Args:
        fiscal_year: Fiscal year whose total OCI needs to be calculated.

    Returns:
        Total accumulated OCI (in millions of USD) for the specified year.
    """

    return _compute_total_oci_for_year(fiscal_year)


@_make_tool
def compute_difference_tool(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Compute a simple arithmetic difference (``new_value − old_value``).

    Args:
        new_value: The more recent numeric value.
        old_value: The earlier numeric value to subtract.

    Returns:
        The raw numeric difference.
    """

    return _compute_difference(new_value, old_value)


@_make_tool
def compute_percentage_change_tool(old_value: Union[int, float], new_value: Union[int, float]) -> str:
    """Return the percentage change from *old_value* to *new_value*.

    Args:
        old_value: The baseline value.
        new_value: The comparative (more recent) value.

    Returns:
        Percentage change rounded to a whole number and suffixed with ``%`` (e.g., ``"71%"``).
    """

    return _compute_percentage_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Distractor / supplementary tools – *not* required for the optimal answer
# ---------------------------------------------------------------------------


@_make_tool
def list_revenue_regions_tool() -> List[str]:
    """List the distinct geographic revenue regions present in the database.

    Args:
    Returns:
        A list of region codes (e.g., ``['APAC', 'EU', 'LATAM', 'NA']``).
    """

    return _list_revenue_regions()


@_make_tool
def get_revenue_for_region_tool(fiscal_year: int, region: str) -> float:
    """Fetch revenue for a specific (year, region) combination.

    Args:
        fiscal_year: Fiscal year of interest (e.g., 2007).
        region:      Region code such as ``'EU'``.

    Returns:
        Revenue figure in millions of USD.
    """

    return _get_revenue_for_region(fiscal_year, region)


# ---------------------------------------------------------------------------
# Public list of tools consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_oci_components_for_year_tool,
    get_component_oci_value_tool,
    compute_total_oci_for_year_tool,
    compute_difference_tool,
    compute_percentage_change_tool,
    # distractors
    list_revenue_regions_tool,
    get_revenue_for_region_tool,
]
