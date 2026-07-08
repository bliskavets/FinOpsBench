from __future__ import annotations

"""tool_proxy.py
A thin wrapper that exposes the helper functions from *tools_augmented.py* as
*smolagents*-compatible tools.  Each wrapper has a **Google-style** docstring
containing explicit `Args:` and `Returns:` sections so that
`smolagents.tools.tool` can auto-generate the JSON schema that LLM back-ends
need when doing function calling.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# Import domain helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_name,
    list_subsidiary_company_ids,
    get_company_name,
    get_employment_headcount,
    list_years_with_headcount,
    sum_full_time_headcount,
)

# ---------------------------------------------------------------------------
# Import the decorator – fall back to a no-op when *smolagents* is absent so
# that offline tests still pass.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover

    def _make_tool(fn):  # type: ignore
        """Fallback that simply returns the original function when the
        *smolagents* package is not installed (e.g. in local/unit-test runs)."""

        return fn


# ---------------------------------------------------------------------------
# Tool wrappers with fully-featured docstrings (required by smolagents)
# ---------------------------------------------------------------------------

@_make_tool
def find_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Return the *company_id* of a company that exactly matches the supplied
    name (case-insensitive).

    Args:
        company_name: The company name to look up.  Matching is
            case-insensitive but must be an exact text match.

    Returns:
        The integer `company_id` if the company exists, otherwise **None**.
    """

    return find_company_id_by_name(company_name)


@_make_tool
def list_subsidiary_company_ids_tool(parent_company_id: int) -> List[int]:
    """List the *direct* subsidiaries of a parent company.

    Args:
        parent_company_id: The numeric identifier of the parent company.

    Returns:
        A list containing the `company_id`s of each direct subsidiary.  The
        list is empty when the parent has no recorded subsidiaries.
    """

    return list_subsidiary_company_ids(parent_company_id)


@_make_tool
def get_company_name_tool(company_id: int) -> Optional[str]:
    """Resolve a `company_id` back to its human-readable name.

    Args:
        company_id: Numeric identifier of the company whose name is desired.

    Returns:
        The company name as a string, or **None** if the id is unknown.
    """

    return get_company_name(company_id)


@_make_tool
def get_employment_headcount_tool(
    company_id: int, year: int, employment_type: str
) -> Optional[int]:
    """Fetch the head-count for a given company / year / employment category.

    Args:
        company_id: Numeric identifier of the company.
        year: Four-digit fiscal year (e.g. ``2004``).
        employment_type: Either ``"full_time"`` or ``"part_time"``.

    Returns:
        The employee head-count as an integer, or **None** when the figure is
        not reported in the database.
    """

    return get_employment_headcount(company_id, year, employment_type)


@_make_tool
def list_years_with_headcount_tool(company_id: int, employment_type: str) -> List[int]:
    """Return the fiscal years for which *any* row exists for a given company.

    Args:
        company_id: Numeric identifier of the company.
        employment_type: ``"full_time"`` or ``"part_time"`` – determines which
            employment category to inspect.

    Returns:
        A list of four-digit years (integers) sorted in ascending order.  The
        list is empty if the database has no entries for the given inputs.
    """

    return list_years_with_headcount(company_id, employment_type)


@_make_tool
def sum_full_time_headcount_tool(company_ids: List[int], year: int) -> Optional[int]:
    """Aggregate full-time head-counts across multiple companies for one year.

    Args:
        company_ids: A list of company identifiers whose full-time employees
            should be summed.
        year: Four-digit fiscal year (e.g. ``2004``).

    Returns:
        The summed full-time head-count as an integer.  If *all* rows are
        missing or contain NULL values, **None** is returned.
    """

    return sum_full_time_headcount(company_ids, year)


# ---------------------------------------------------------------------------
# Public export – imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    find_company_id_by_name_tool,
    list_subsidiary_company_ids_tool,
    get_company_name_tool,
    get_employment_headcount_tool,
    list_years_with_headcount_tool,
    sum_full_time_headcount_tool,
]
