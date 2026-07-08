from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
A *thin* bridging layer so that external scripts (e.g. ``agent_runner.py``)
can access the domain-specific helper functions contained in *tools_augmented*
via the @_make_tool decorator supplied by **smolagents**.  Only **wrappers** are
introduced – the business logic remains in *tools_augmented*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_canonical_categories,
    list_aliases_for_category,
    resolve_to_canonical,
    get_amount_for_year,
    calculate_difference,
)

###############################################################################
# Wrapper functions (decorated so smolagents recognises them as callable tools)
###############################################################################


@_make_tool
def search_canonical_categories_tool(keyword: str) -> List[str]:
    """Return canonical category names containing *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for inside ``canonical_name``.

    Returns:
        Alphabetically-sorted list of canonical category strings.
    """

    return search_canonical_categories(keyword)


@_make_tool
def list_aliases_for_category_tool(canonical_name: str) -> List[str]:
    """List every textual alias registered for *canonical_name*.

    Args:
        canonical_name: Exact canonical category name.

    Returns:
        List of alias strings (can be empty).
    """

    return list_aliases_for_category(canonical_name)


@_make_tool
def resolve_to_canonical_tool(text: str) -> str:
    """Resolve arbitrary *text* (alias or canonical) to its canonical name.

    Args:
        text: Any recognised alias or canonical category label.

    Returns:
        The canonical category name corresponding to *text*.
    """

    return resolve_to_canonical(text)


@_make_tool
def get_amount_for_year_tool(canonical_name: str, year: int) -> int:
    """Return the amount (in millions of USD) for *canonical_name* and *year*.

    Args:
        canonical_name: Canonical category name.
        year: Fiscal year (e.g., 2012).

    Returns:
        Integer amount in millions of USD.
    """

    return get_amount_for_year(canonical_name, year)


@_make_tool
def calculate_difference_tool(newer_value: int, older_value: int) -> int:
    """Compute ``newer_value − older_value`` (may be negative).

    Args:
        newer_value: Most recent value.
        older_value: Prior value.

    Returns:
        Arithmetic difference.
    """

    return calculate_difference(newer_value, older_value)


###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    search_canonical_categories_tool,
    list_aliases_for_category_tool,
    resolve_to_canonical_tool,
    get_amount_for_year_tool,
    calculate_difference_tool,
]
