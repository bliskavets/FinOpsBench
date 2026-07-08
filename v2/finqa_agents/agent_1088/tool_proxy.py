from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions defined in ``tools_augmented.py``
as *smolagents* tools.  ``agent_runner.py`` simply does
``from tool_proxy import TOOLS`` to obtain the list of ready-to-use tool
objects.

Each helper is wrapped with the ``@smolagents.tools.tool`` decorator which
converts a plain Python function into a *Tool* instance understood by
*smolagents*.  The wrappers are intentionally thin – they only forward the
arguments and the return value.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Original helper functions (imported from tools_augmented.py)              
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_subsidiaries,
    get_company_sector,
    get_company_generation_breakdown,
    get_company_total_capacity,
    get_total_capacity_for_parent,
    list_companies_by_sector,
)

# ---------------------------------------------------------------------------
#  Thin wrappers that add the @tool decorator                                
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool(parent_only: bool = False) -> List[str]:
    """Return company names that exist in the database.

    Args:
        parent_only (bool, optional):
            When *False* (default) every company name in the database is
            returned.  When *True* only *parent* company names that have at
            least one subsidiary are returned.

    Returns:
        List[str]: A list of company names.
    """

    return list_companies(parent_only=parent_only)


@_make_tool
def list_subsidiaries_tool(parent_name: str) -> List[str]:
    """Return subsidiaries whose recorded *parent_name* matches the input.

    Args:
        parent_name (str): The **parent company** name (case-insensitive).

    Returns:
        List[str]: Subsidiary company names belonging to *parent_name*.
    """

    return list_subsidiaries(parent_name)


@_make_tool
def get_company_sector_tool(company_name: str) -> str:
    """Return the sector recorded for *company_name*.

    Args:
        company_name (str): A company name (case-insensitive).

    Returns:
        str: Sector value stored for the company (e.g. "utility").
    """

    return get_company_sector(company_name)


@_make_tool
def get_company_generation_breakdown_tool(company_name: str) -> List[Tuple[str, int]]:
    """Return the (fuel_type, capacity_mw) breakdown for *company_name*.

    Args:
        company_name (str): Subsidiary company name.

    Returns:
        List[Tuple[str, int]]: List of tuples (fuel_type, capacity_mw).
    """

    return get_company_generation_breakdown(company_name)


@_make_tool
def get_company_total_capacity_tool(company_name: str) -> int:
    """Return total dependable capacity (MW) for the specified company.

    Args:
        company_name (str): Subsidiary company name.

    Returns:
        int: Total dependable capacity (MW).
    """

    return get_company_total_capacity(company_name)


@_make_tool
def get_total_capacity_for_parent_tool(parent_name: str) -> int:
    """Return aggregate dependable capacity for *parent_name*.

    Args:
        parent_name (str): Parent company name.

    Returns:
        int: Aggregate capacity (MW) for all subsidiaries of the parent.
    """

    return get_total_capacity_for_parent(parent_name)


@_make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:
    """Return companies whose sector equals *sector*.

    Args:
        sector (str): Sector to filter by (e.g. "utility").

    Returns:
        List[str]: Company names that belong to the given sector.
    """

    return list_companies_by_sector(sector)

# ---------------------------------------------------------------------------
#  Public export – list of tool objects                                      
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    list_subsidiaries_tool,
    get_company_sector_tool,
    get_company_generation_breakdown_tool,
    get_company_total_capacity_tool,
    get_total_capacity_for_parent_tool,
    list_companies_by_sector_tool,
]
