from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *smolagents*-compatible tool wrappers that the agent will use.
All wrappers must have *fully-specified* Google-style docstrings so that
`smolagents` can generate a JSON schema for function calling.  Omitting a
parameter description causes a run-time `DocstringParsingException`, which is
why this file exists – to satisfy those parsing requirements.

The lower-level business logic lives in ``tools_augmented.py``; here we only
wrap those functions with the ``@smolagents.tools.tool`` decorator and export
them in a list called ``TOOLS``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_property_ids_with_lease_expiring,
    get_property_sqft,
    get_property_name,
    list_cities_with_leases_expiring,
)

###############################################################################
# Primary reasoning tools
###############################################################################


@_make_tool
def get_property_ids_with_lease_expiring_tool(year: int, lease_type: str = "office") -> List[int]:
    """Return the IDs of properties whose lease of the given *type* expires in *year*.

    Args:
        year: The calendar year to filter on (e.g. ``2020``).
        lease_type: The lease category to consider (default ``"office"``).
            Passing another value such as ``"storage"`` will yield a different
            – mostly irrelevant – set of results.

    Returns:
        A list of unique ``property_id`` integers that match the criteria.
    """

    return get_property_ids_with_lease_expiring(year, lease_type)


@_make_tool
def get_property_sqft_tool(property_id: int) -> int:
    """Return the occupied square footage for the specified property.

    Args:
        property_id: The primary-key identifier of the property record in the
            database.

    Returns:
        The ``occupied_sqft`` value (integer, in square feet).
    """

    return get_property_sqft(property_id)


###############################################################################
# Supplementary / distraction tools – **not required** for the optimal answer
###############################################################################


@_make_tool
def get_property_name_tool(property_id: int) -> str:
    """Translate a *property_id* into its human-readable name.

    Args:
        property_id: The primary-key value of the property whose name is
            desired.

    Returns:
        The formal name / address string of the property.
    """

    return get_property_name(property_id)


@_make_tool
def list_cities_with_leases_expiring_tool(year: int) -> List[str]:
    """List the cities that have **any** lease expiring in the supplied year.

    Args:
        year: Calendar year to inspect for lease expirations (all lease types).

    Returns:
        A list of city names that contain at least one property with a lease
        expiring in that year.
    """

    return list_cities_with_leases_expiring(year)


###############################################################################
# Public export – imported by agent_runner.py
###############################################################################

TOOLS = [
    get_property_ids_with_lease_expiring_tool,
    get_property_sqft_tool,
    get_property_name_tool,
    list_cities_with_leases_expiring_tool,
]
