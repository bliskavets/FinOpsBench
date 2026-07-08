from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions from *tools_augmented.py* as
*smolagents*-compatible callables so that *agent_runner.py* can import the
``TOOLS`` list and construct a ToolCallingAgent.

Every wrapped function **must** have a fully-specified Google-style docstring
(i.e. include *Args* / *Returns* sections) otherwise smolagents’ automatic
JSON-schema generator will raise an exception.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_year_id,
    get_metric_id,
    get_asbestos_value_by_ids,
    get_asbestos_new_cases_filed,
    get_asbestos_total_cases,
    list_regions,
    get_region_outstanding_cases,
    get_litigation_costs,
)

###############################################################################
# Core tools – required to answer the target question
###############################################################################


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Return the internal surrogate key for a calendar *year*.

    Args:
        year: Calendar year (e.g. ``2010``).

    Returns:
        The integer ``year_id`` that represents *year* in the ``years`` table.
    """
    return get_year_id(year)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal surrogate key for a *metric* stored in the DB.

    Args:
        metric_name: Name of the metric (e.g. ``"new_cases_filed"`` or
            ``"total_cases"``).

    Returns:
        The integer ``metric_id`` corresponding to *metric_name* in the
        ``metrics`` reference table.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_asbestos_value_by_ids_tool(year_id: int, metric_id: int) -> int:
    """Return the asbestos statistic for a *(year_id, metric_id)* pair.

    Args:
        year_id: Surrogate key obtained from :pyfunc:`get_year_id_tool`.
        metric_id: Surrogate key obtained from :pyfunc:`get_metric_id_tool`.

    Returns:
        The numeric value stored in ``asbestos_stats`` for the supplied
        identifiers.
    """
    return get_asbestos_value_by_ids(year_id, metric_id)


###############################################################################
# Convenience wrappers (single-hop)
###############################################################################


@_make_tool
def get_asbestos_new_cases_filed_tool(year: int) -> int:
    """Return the number of new asbestos cases filed in *year*.

    Args:
        year: Calendar year (e.g. ``2010``).

    Returns:
        Count of new asbestos cases filed during *year*.
    """
    return get_asbestos_new_cases_filed(year)


@_make_tool
def get_asbestos_total_cases_tool(year: int) -> int:
    """Return the total asbestos cases outstanding at year-end for *year*.

    Args:
        year: Calendar year.

    Returns:
        Count of asbestos cases outstanding as of 31 December of *year*.
    """
    return get_asbestos_total_cases(year)

###############################################################################
# Decoy / supplementary tools – not required for the optimal reasoning chain
###############################################################################


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the list of regions present in the regional statistics table.

    Args:
        None

    Returns:
        A list of region names (strings).
    """
    return list_regions()


@_make_tool
def get_region_outstanding_cases_tool(region: str, year: int) -> Optional[int]:
    """Return outstanding asbestos cases for a specific *region* in *year*.

    Args:
        region: Region name as returned by :pyfunc:`list_regions_tool`.
        year: Calendar year (e.g. ``2010``).

    Returns:
        The number of outstanding cases for the *(region, year)* pair, or
        ``None`` if the database has no entry for that combination.
    """
    return get_region_outstanding_cases(region, year)


@_make_tool
def get_litigation_costs_tool(year: int) -> float:
    """Return the litigation defence costs for *year* (millions USD).

    Args:
        year: Calendar year (e.g. ``2010``).

    Returns:
        Litigation costs expressed in **millions** of USD for the given *year*.
    """
    return get_litigation_costs(year)

###############################################################################
# Public export expected by agent_runner.py
###############################################################################

TOOLS = [
    get_year_id_tool,
    get_metric_id_tool,
    get_asbestos_value_by_ids_tool,
    get_asbestos_new_cases_filed_tool,
    get_asbestos_total_cases_tool,
    list_regions_tool,
    get_region_outstanding_cases_tool,
    get_litigation_costs_tool,
]
