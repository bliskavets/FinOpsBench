from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper layer that exposes the domain-specific helper functions found
in *tools_augmented.py* as *smolagents*-compatible tools.

Each public helper is wrapped with the ``@smolagents.tools.tool`` decorator so
that the *smolagents* runtime can generate the appropriate JSON-schema and
invoke it when the LLM issues a tool call.

The list ``TOOLS`` is imported by *agent_runner.py* and therefore must contain
**exactly** the wrapper callables (not the raw helpers).
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    resolve_region_alias,
    get_region_acres,
    get_total_company_acres,
    calculate_percentage,
    list_all_region_aliases,
    get_average_acres,
)

###############################################################################
#                              Tool wrappers                                  #
###############################################################################

@_make_tool
def resolve_region_alias_tool(name: str) -> int:
    """Resolve a free-form region *name* (alias or canonical) to its numeric
    ``region_id``.

    Args:
        name: Any recognised region name or alias (e.g. "USA", "u.s.").

    Returns:
        The internal integer ``region_id`` corresponding to *name*.
    """
    return resolve_region_alias(name)


@_make_tool
def get_region_acres_tool(region_identifier: Union[int, str], year: int) -> int:
    """Return net undeveloped acres (in thousands) for a region and year.

    Args:
        region_identifier: Either the numeric ``region_id`` *or* any recognised
            alias/canonical name (e.g. "u.s.").
        year: Four-digit fiscal year (e.g. 2015).

    Returns:
        Net undeveloped acres expressed in **thousands** of acres.
    """
    return get_region_acres(region_identifier, year)


@_make_tool
def get_total_company_acres_tool(year: int) -> int:
    """Return the company-wide total undeveloped acres for *year*.

    Args:
        year: Four-digit fiscal year (e.g. 2015).

    Returns:
        Total undeveloped acres (in thousands) for the entire company.
    """
    return get_total_company_acres(year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute ``part / whole × 100`` and format as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to round to (default = 1).

    Returns:
        Percentage as a string with the requested precision, e.g. "9.2%".
    """
    return calculate_percentage(part, whole, decimals)


# ------------------------------- Distractors ---------------------------------
@_make_tool
def list_all_region_aliases_tool(region_name: str) -> List[str]:
    """Return every registered alias for *region_name*.

    Args:
        region_name: Canonical region name such as "u.s." or "e.g.".

    Returns:
        A list of lower-case alias strings for the region.
    """
    return list_all_region_aliases(region_name)


@_make_tool
def get_average_acres_tool(region: str, start_year: int, end_year: int) -> float:
    """Return the average undeveloped acres for *region* across a year range.

    Args:
        region: Any recognised region alias or canonical name.
        start_year: First year in the interval (inclusive).
        end_year: Last year in the interval (inclusive).

    Returns:
        Average undeveloped acres (in thousands) over the specified interval.
    """
    return get_average_acres(region, start_year, end_year)

###############################################################################
#                        Registry consumed by agent_runner                    #
###############################################################################

TOOLS = [
    resolve_region_alias_tool,
    get_region_acres_tool,
    get_total_company_acres_tool,
    calculate_percentage_tool,
    list_all_region_aliases_tool,  # distractor
    get_average_acres_tool,        # distractor
]