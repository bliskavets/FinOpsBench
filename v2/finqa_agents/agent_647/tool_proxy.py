from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin adapter layer that exposes the domain-specific helper functions
contained in *tools_augmented.py* to a HuggingFace **smolagents**
`ToolCallingAgent`.  Each helper is wrapped with the
`@smolagents.tools.tool` decorator so that the agent can discover and invoke
it via the function’s docstring / signature.

Only five tools are actually required to solve the task, but we expose all of
them so that the agent has the same flexibility as in the reference
*agent.py* implementation shipped with the synthetic environment.
"""

from typing import Optional, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_category_code,
    get_obligation_amount_by_code,
    get_total_contractual_obligations,
    list_available_category_codes,
    list_regions_for_category,
)

###############################################################################
# Wrapped domain functions
###############################################################################


@_make_tool
def get_category_code_tool(description: str) -> Optional[str]:
    """Return the internal obligation *category code* for a human-readable description.

    Example: ``get_category_code_tool("purchase_obligations")`` → ``"PUR"``.

    Args:
        description: Obligation type written with spaces or underscores, case
            insensitive (e.g. "purchase_obligations", "Lease Obligations").

    Returns:
        The short code such as "PUR" or ``None`` if the description cannot be
        resolved.
    """

    return get_category_code(description)


@_make_tool
def get_obligation_amount_by_code_tool(code: str, year: int) -> Optional[float]:
    """Return the dollar amount (in *millions* of USD) for a given obligation.

    Args:
        code: Internal category code (e.g. "PUR", "TOT").
        year: Calendar year (e.g. 2015).

    Returns:
        The amount expressed in millions of USD, or ``None`` when no row
        exists for the specified key.
    """

    return get_obligation_amount_by_code(code, year)


@_make_tool
def get_total_contractual_obligations_tool(year: int) -> Optional[float]:
    """Convenience wrapper that fetches the *total* contractual obligations.

    Args:
        year: Calendar year (e.g. 2015).

    Returns:
        Total contractual obligations in millions of USD, or ``None`` if
        missing.
    """

    return get_total_contractual_obligations(year)


@_make_tool
def list_available_category_codes_tool() -> List[str]:
    """List every obligation category code present in the database.

    Returns:
        Sorted list of codes such as ``["LEA", "LTM", "OFF", "PUR", "TOT"]``.
    """

    return list_available_category_codes()


@_make_tool
def list_regions_for_category_tool(code: str, year: int) -> List[str]:
    """Return geographic regions linked to the specified obligation entry.

    This information is *not* necessary for solving the percentage question
    but is exposed to mirror the complete original toolset.

    Args:
        code: Obligation category code (e.g. "PUR").
        year: Calendar year (e.g. 2015).

    Returns:
        List of region names.  Might be an empty list if no mapping exists.
    """

    return list_regions_for_category(code, year)


###############################################################################
# The list imported by agent_runner.py
###############################################################################

TOOLS = [
    get_category_code_tool,
    get_obligation_amount_by_code_tool,
    get_total_contractual_obligations_tool,
    list_available_category_codes_tool,
    list_regions_for_category_tool,
]
