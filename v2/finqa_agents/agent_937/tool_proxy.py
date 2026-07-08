from __future__ import annotations

"""tool_proxy.py – bridges the low-level helpers in *tools_augmented.py* with
HuggingFace’s *smolagents* runtime.

For every public helper in *tools_augmented.py* we expose a thin wrapper
function decorated with `@_make_tool`.  These wrappers simply forward the call
and add richly-structured docstrings so that *smolagents* can auto-generate a
JSON schema for the parameters / return types.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_change_id_for_year,
    get_headline_change_amount,
    get_cause_ids_by_keyword,
    list_causes_for_change,
    get_breakdown_amount,
    get_breakdown_amount_by_keyword,
    list_years_with_increase,
    get_total_breakdown_for_change,
)

###############################################################################
# Core wrappers (needed for the optimal reasoning path)
###############################################################################

@_make_tool
def find_change_id_for_year_tool(year: int, direction: Optional[str] = None) -> int:
    """Retrieve the internal identifier of the *investing-activity* change.

    Args:
        year: Fiscal year of interest (e.g. ``2003``).
        direction: Optional filter – pass ``"increase"`` or ``"decrease"`` to
            restrict the search.  When *None* any direction is accepted.

    Returns:
        Integer **id** of the matching record in ``investing_activity_changes``.
    """

    return find_change_id_for_year(year, direction)


@_make_tool
def get_headline_change_amount_tool(change_id: int) -> float:
    """Return the *absolute* headline amount for a given change record.

    Args:
        change_id: Identifier obtained from ``find_change_id_for_year_tool``.

    Returns:
        Amount of the change in **millions of USD**.
    """

    return get_headline_change_amount(change_id)


@_make_tool
def get_cause_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Return cause identifiers whose name contains *keyword*.

    Args:
        keyword: Sub-string searched case-insensitively inside ``causes.name``.

    Returns:
        List of integer **cause_id** values.  May be empty if no match found.
    """

    return get_cause_ids_by_keyword(keyword)


@_make_tool
def list_causes_for_change_tool(change_id: int) -> List[Tuple[int, str, float]]:
    """List every cause contributing to the specified headline change.

    Args:
        change_id: Identifier from ``find_change_id_for_year_tool``.

    Returns:
        A list of tuples ``(cause_id, cause_name, amount_million)``.
    """

    return list_causes_for_change(change_id)


@_make_tool
def get_breakdown_amount_tool(change_id: int, cause_id: int) -> float:
    """Return the share of the change attributed to a single cause.

    Args:
        change_id: Headline change identifier.
        cause_id:  Cause identifier.

    Returns:
        Contribution in **millions of USD**.  Raises if pair does not exist.
    """

    return get_breakdown_amount(change_id, cause_id)


@_make_tool
def get_breakdown_amount_by_keyword_tool(
    year: int, keyword: str, direction: Optional[str] = None
) -> float:
    """Convenience helper – total contribution of all causes matching *keyword*.

    Args:
        year: Fiscal year of interest.
        keyword: Sub-string searched inside cause names.
        direction: Optional filter (``"increase"`` or ``"decrease"``).

    Returns:
        Sum of contribution amounts (in millions USD) for the matching causes.
    """

    return get_breakdown_amount_by_keyword(year, keyword, direction)

###############################################################################
# Supplementary / distraction wrappers – not required for the optimal answer
###############################################################################

@_make_tool
def list_years_with_increase_tool() -> List[int]:
    """Return all fiscal years that show an *increase* in the metric.

    Returns:
        Ascending list of years where ``direction = 'increase'``.
    """

    return list_years_with_increase()


@_make_tool
def get_total_breakdown_for_change_tool(change_id: int) -> float:
    """Sum *all* breakdown rows for the provided change_id.

    Args:
        change_id: Identifier in ``investing_activity_changes``.

    Returns:
        Arithmetic sum (can be negative) of every breakdown component.
    """

    return get_total_breakdown_for_change(change_id)

###############################################################################
# Aggregate the exported tools – this is what *agent_runner.py* consumes.
###############################################################################

TOOLS = [
    find_change_id_for_year_tool,
    get_headline_change_amount_tool,
    get_cause_ids_by_keyword_tool,
    list_causes_for_change_tool,
    get_breakdown_amount_tool,
    get_breakdown_amount_by_keyword_tool,
    list_years_with_increase_tool,
    get_total_breakdown_for_change_tool,
]
