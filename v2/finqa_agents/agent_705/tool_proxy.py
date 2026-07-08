from __future__ import annotations

"""tool_proxy.py

Expose domain-specific helpers (implemented in ``tools_augmented.py``) as
*smolagents*-compatible tools.  Each wrapper keeps the **exact same signature**
as its underlying helper while adding a rich docstring so that
`smolagents.tools.tool` can derive a JSON schema for function calling.

The list ``TOOLS`` is what ``agent_runner.py`` imports and passes to the
LLM-powered ``ToolCallingAgent``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers that query the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_security_names,
    get_security_names_by_category,
    get_security_id,
    list_available_years_for_security,
    get_fair_value_by_security_id_and_year,
    get_security_attribute,
)

###############################################################################
# 🛠️  Wrapper functions (decorated for smolagents)                            #
###############################################################################


@_make_tool
def list_all_security_names_tool() -> List[str]:
    """Return every security name present in the database, sorted alphabetically.

    Args:
    Returns:
        A list of security names sorted A→Z.
    """

    return list_all_security_names()


@_make_tool
def get_security_names_by_category_tool(category: str) -> List[str]:
    """Return all security names that belong to *category* (case-insensitive).

    Args:
        category: Security category as stored in the DB (e.g. "Fixed Income").
    Returns:
        Alphabetically-sorted list of matching security names.
    """

    return get_security_names_by_category(category)


@_make_tool
def get_security_id_tool(security_name: str) -> int:
    """Translate a security name into its internal numeric identifier.

    Args:
        security_name: Full name of the security as it appears in the DB.
    Returns:
        Primary-key integer ID for that security.
    """

    return get_security_id(security_name)


@_make_tool
def list_available_years_for_security_tool(security_name: str) -> List[int]:
    """List fiscal years that have fair-value data for the given security.

    Args:
        security_name: The exact security name whose year coverage is requested.
    Returns:
        A list of fiscal years (integers) sorted in ascending order.
    """

    return list_available_years_for_security(security_name)


@_make_tool
def get_fair_value_by_security_id_and_year_tool(security_id: int, year: int) -> float:
    """Return the year-end fair value (in millions) for the specified security & year.

    Args:
        security_id: Internal numeric identifier of the security.
        year: Fiscal year for which the fair value is requested (e.g. 2009).
    Returns:
        Fair value expressed in millions of USD.
    """

    return get_fair_value_by_security_id_and_year(security_id, year)


@_make_tool
def get_security_attribute_tool(security_name: str, attribute: str) -> Optional[str]:
    """Return the value of *attribute* for *security_name*, when such attribute exists.

    Args:
        security_name: Full security name as stored in the database.
        attribute: Attribute key (e.g. "average_credit_rating").
    Returns:
        The attribute value as a string, or ``None`` if the attribute is absent.
    """

    return get_security_attribute(security_name, attribute)

###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_all_security_names_tool,
    get_security_names_by_category_tool,
    get_security_id_tool,
    list_available_years_for_security_tool,
    get_fair_value_by_security_id_and_year_tool,
    get_security_attribute_tool,
]
