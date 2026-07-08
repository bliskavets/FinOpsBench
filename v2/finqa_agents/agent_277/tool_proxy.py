from __future__ import annotations

"""tool_proxy.py – Glue layer between *tools_augmented.py* and smolagents.

This module exposes the *business-logic* helpers implemented in
``tools_augmented.py`` as **smolagents-compatible** tools so that the LLM
agent defined in *agent_runner.py* can call them by name.

Each wrapper:
1. Is decorated with ``@_make_tool`` so that smolagents can pick it up.
2. Provides a complete, Google-style docstring with **Args** and **Returns**
   sections – a requirement for the automatic JSON-schema generation used by
   the framework.

Finally, all tool callables are collected in the public ``TOOLS`` list that
*agent_runner.py* imports.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    calculate_percentage,
    get_category_group,
    get_category_id_by_alias,
    get_category_name,
    get_membership_value,
    list_all_category_aliases,
    list_membership_records,
)

###############################################################################
# 1️⃣  Category / alias helpers
###############################################################################


@_make_tool
def get_category_id_by_alias_tool(alias: str) -> Optional[int]:
    """Resolve a business alias (e.g. "smart", "hmo") to its *category_id*.

    Args:
        alias: A short human-readable alias that should map to an internal
            ``category_id`` stored in the database.

    Returns:
        The numeric ``category_id`` if the alias exists, otherwise ``None``.
    """

    return get_category_id_by_alias(alias)


@_make_tool
def get_category_name_tool(category_id: int) -> Optional[str]:
    """Return the formal business label for a given ``category_id``.

    Args:
        category_id: The canonical identifier obtained via
            ``get_category_id_by_alias_tool``.

    Returns:
        The full *category_name* if the ID exists, otherwise ``None``.
    """

    return get_category_name(category_id)


@_make_tool
def get_category_group_tool(category_id: int) -> Optional[str]:
    """Return the broader *category_group* that a category belongs to.

    Mostly a *distractor* utility; it is not required for the optimal plan but
    is included here for completeness so that the exposed tool-set mirrors the
    entire ``tools_augmented.py`` surface.

    Args:
        category_id: Numeric identifier of the category.

    Returns:
        The category group (string) if available, else ``None``.
    """

    return get_category_group(category_id)

###############################################################################
# 2️⃣  Membership retrieval helpers
###############################################################################


@_make_tool
def list_membership_records_tool(
    category_id: int,
    year: Optional[int] | None = None,
    segment: str = "commercial_medical",
) -> List[Tuple[str, int, int]]:
    """List *all* membership records for a category, optionally filtered.

    Args:
        category_id: Canonical numeric identifier of the product segment.
        year: If provided, restrict results to a specific fiscal year
            (e.g. ``2007``).  Pass ``None`` to fetch every available year.
        segment: Business segment filter (default ``"commercial_medical"``).

    Returns:
        A list of 3-tuples ``(membership_type, year, members)`` ordered by year
        and membership_type.
    """

    return list_membership_records(category_id, year, segment)


@_make_tool
def get_membership_value_tool(
    category_id: int,
    membership_type: str,
    year: int,
    segment: str = "commercial_medical",
) -> Optional[int]:
    """Fetch a specific membership figure from the database.

    Args:
        category_id: Canonical numeric identifier of the product segment.
        membership_type: Metric name (e.g., ``"fully_insured"`` or
            ``"total_commercial_medical"``).
        year: Fiscal year of interest (e.g., ``2007``).
        segment: Business segment to query (default ``"commercial_medical"``).

    Returns:
        The membership count if present, otherwise ``None``.
    """

    return get_membership_value(category_id, membership_type, year, segment)

###############################################################################
# 3️⃣  Numeric helper
###############################################################################


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 2) -> float:
    """Compute a percentage and round to the desired precision.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.  Must be non-zero.
        decimals: Number of decimal places to round the result to (default 2).

    Returns:
        The computed percentage as a floating-point number.
    """

    return calculate_percentage(part, whole, decimals)

###############################################################################
# 4️⃣  Additional *distractor* utility
###############################################################################


@_make_tool
def list_all_category_aliases_tool() -> List[Tuple[int, str]]:
    """Return every ``(category_id, alias)`` pair stored in the database.

    Args:
        None

    Returns:
        A list of tuples pairing the numeric ``category_id`` with each of its
        registered aliases.
    """

    return list_all_category_aliases()

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    get_category_id_by_alias_tool,
    get_category_name_tool,
    get_category_group_tool,
    list_membership_records_tool,
    get_membership_value_tool,
    calculate_percentage_tool,
    list_all_category_aliases_tool,
]
