from __future__ import annotations

"""tool_proxy.py
Wrappers around the helpers defined in *tools_augmented.py* so that they can
be consumed by a `smolagents` ToolCallingAgent.  The only purpose of this file
is to expose the helpers through the `@_make_tool` decorator **and** to supply
fully-specified Google-style docstrings for *every* argument.  The latter is
required because `smolagents` converts the docstrings into JSON-schemas – an
omitted argument description breaks that process (see traceback in the task
statement).

No business logic lives here – each wrapper immediately delegates to its
counterpart in *tools_augmented.py*.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export the domain helpers (prefixed with an underscore to discourage
# accidental import from outside this module).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    find_company_id as _find_company_id,
    list_award_types as _list_award_types,
    get_award_type_id as _get_award_type_id,
    get_grant_fair_values as _get_grant_fair_values,
    calculate_average as _calculate_average,
    calculate_percent_change as _calculate_percent_change,
    get_average_fair_value_for_company_award_year as _get_avg_fv_for_company_award_year,
)

# ---------------------------------------------------------------------------
# Tool wrappers – the decorator registers the functions with *smolagents*.
# The docstrings follow the exact pattern expected by the library:
#   Summary paragraph
#   Args:
#       name: description
#       ...
#   Returns:
#       description
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of **all** companies stored in the synthetic database.

    Args:
    Returns:
        A list containing the company names sorted alphabetically.
    """

    return _list_companies()


@_make_tool
def find_company_id_tool(company_name: str) -> int:
    """Resolve a company name to its internal identifier.

    Args:
        company_name: The (case-insensitive) name of the company, e.g.
            "ACME Corp".
    Returns:
        The integer `company_id` corresponding to *company_name*.
    """

    return _find_company_id(company_name)


@_make_tool
def list_award_types_tool() -> List[str]:
    """Return the textual labels of every award / compensation type defined.

    Args:
    Returns:
        A list of award-type names such as ``["RSU", "SVA", ...]``.
    """

    return _list_award_types()


@_make_tool
def get_award_type_id_tool(award_type_name: str) -> int:
    """Return the internal ID corresponding to an award type name.

    Args:
        award_type_name: Textual name of the award type, e.g. ``"RSU"``.
    Returns:
        The integer `award_type_id` for *award_type_name*.
    """

    return _get_award_type_id(award_type_name)


@_make_tool
def get_grant_fair_values_tool(
    company_id: int,
    award_type_id: int,
    year: int,
    include_cancelled: bool = False,
) -> List[float]:
    """Retrieve grant-date fair values that satisfy the supplied filters.

    Args:
        company_id: Identifier of the company whose grants are requested.
        award_type_id: Identifier of the award type (e.g. the value returned
            by ``get_award_type_id_tool("RSU")``).
        year: Calendar year for which the grants should be fetched.
        include_cancelled: If ``True``, include grants that were subsequently
            cancelled or forfeited; otherwise such grants are excluded.
    Returns:
        A list of *fair_value* numbers (floats).  The list can be empty if no
        grants match the criteria.
    """

    return _get_grant_fair_values(company_id, award_type_id, year, include_cancelled)


@_make_tool
def calculate_average_tool(values: List[float]) -> Optional[float]:
    """Compute the arithmetic mean of a list of numeric values.

    Args:
        values: A list of floats or ints.  Can be empty.
    Returns:
        The arithmetic mean of *values*, or ``None`` if *values* is empty.
    """

    return _calculate_average(values)


@_make_tool
def calculate_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value*.

    Args:
        old_value: The base value.
        new_value: The value after the change.
    Returns:
        Percent change expressed as a float.  A positive result represents an
        increase, a negative result a decrease.
    """

    return _calculate_percent_change(old_value, new_value)


@_make_tool
def get_average_fair_value_for_company_award_year_tool(
    company_name: str,
    award_type_name: str,
    year: int,
) -> float:
    """Return the *average* fair value for the specified parameters.

    Internally chains several lower-level helpers but is exposed as a single
    convenience tool for the agent.

    Args:
        company_name: Human-readable company name (case-insensitive).
        award_type_name: Name of the award type, e.g. ``"RSU"``.
        year: Calendar year for which the average should be computed.
    Returns:
        The average fair-value (float) for the matching grants.
    """

    return _get_avg_fv_for_company_award_year(company_name, award_type_name, year)


# ---------------------------------------------------------------------------
# Inventory consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    find_company_id_tool,
    list_award_types_tool,
    get_award_type_id_tool,
    get_grant_fair_values_tool,
    calculate_average_tool,
    calculate_percent_change_tool,
    get_average_fair_value_for_company_award_year_tool,
]
