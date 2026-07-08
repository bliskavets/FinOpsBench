from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes the low-level helpers implemented in
``tools_augmented.py`` as *smolagents*-compatible **tools**.

Each wrapper fulfils two requirements:
1. It is decorated with ``@_make_tool`` so that *smolagents* recognises it
   as a callable tool.
2. Its docstring follows the Google-style *Args / Returns* convention that
   the library’s docstring-parser expects.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    get_snapshot_id,
    list_liability_categories,
    get_liability_amount,
    sum_liabilities,
    calculate_percentage,
    get_average_liability_for_org,
    list_organizations,
)

###############################################################################
# Primary tools required to solve the evaluation task
###############################################################################


@_make_tool
def get_snapshot_id_tool(org_name: str, year: int, date_label: str) -> int:  # noqa: D401
    """Return the *snapshot_id* for the given organisation / year / date.

    Args:
        org_name: Full legal name of the organisation (case-insensitive).
        year: Four-digit calendar year (e.g., ``2011``).
        date_label: Human-readable date label such as ``"december 31"``
            (case-insensitive).

    Returns:
        Integer identifier that uniquely represents the requested accounting
        snapshot inside the synthetic database.
    """

    return get_snapshot_id(org_name, year, date_label)


@_make_tool
def list_liability_categories_tool(snapshot_id: int) -> List[str]:  # noqa: D401
    """List all *liability category names* available within a snapshot.

    Args:
        snapshot_id: Identifier produced by
            :pyfunc:`get_snapshot_id_tool`.

    Returns:
        Alphabetically-sorted list of lower-case category names, e.g.,
        ``["home equity", "residential mortgages"]``.
    """

    return list_liability_categories(snapshot_id)


@_make_tool
def get_liability_amount_tool(snapshot_id: int, category_name: str) -> float:  # noqa: D401
    """Fetch the monetary amount for a single liability category.

    Args:
        snapshot_id: Accounting snapshot identifier.
        category_name: Liability category to query (case-insensitive).

    Returns:
        Numeric value expressed in *millions of USD*.
    """

    return get_liability_amount(snapshot_id, category_name)


@_make_tool
def sum_liabilities_tool(snapshot_id: int) -> float:  # noqa: D401
    """Sum **all** liabilities present in a snapshot.

    Args:
        snapshot_id: Identifier of the snapshot whose liabilities should be
            aggregated.

    Returns:
        Total liabilities (in millions USD).
    """

    return sum_liabilities(snapshot_id)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, round_to_int: bool = True) -> str:  # noqa: D401,E501
    """Convert a ratio to a human-readable percentage string (e.g., ``"64%"``).

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
        round_to_int: When *True* (default) rounds the result to the nearest
            integer percentage.

    Returns:
        Percentage formatted as a string with a trailing ``%`` sign.
    """

    return calculate_percentage(numerator, denominator, round_to_int)

###############################################################################
# Supplementary / distractor tools – not needed for the optimal solution
###############################################################################


@_make_tool
def get_average_liability_for_org_tool(org_name: str, category_name: str) -> float:  # noqa: D401,E501
    """Return the arithmetic mean liability for *category_name* across all years.

    Args:
        org_name: Name of the organisation (case-insensitive).
        category_name: Liability category whose historical average is desired.

    Returns:
        Average amount in millions USD for the specified organisation / category.
    """

    return get_average_liability_for_org(org_name, category_name)


@_make_tool
def list_organizations_tool() -> List[str]:  # noqa: D401
    """List all organisations present in the synthetic database.

    Args:
    Returns:
        Alphabetically-sorted list of organisation names.
    """

    return list_organizations()

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    get_snapshot_id_tool,
    list_liability_categories_tool,
    get_liability_amount_tool,
    sum_liabilities_tool,
    calculate_percentage_tool,
    # The two helpers below are *not* essential for the evaluation but are
    # exposed to mirror the full toolset and distract the agent.
    get_average_liability_for_org_tool,
    list_organizations_tool,
]
