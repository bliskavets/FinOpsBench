from __future__ import annotations
"""tool_proxy.py

Wrap every *public* helper from ``tools_augmented.py`` with the
``@tool`` decorator provided by HuggingFace **smolagents** so the LLM can
invoke them via the JSON-function calling mechanism.

The decorated callables are gathered into the ``TOOLS`` list that
``agent_runner.py`` imports.
"""

from typing import Dict, List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers coming from the augmented tooling module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    list_known_aliases,
    resolve_to_canonical,
    get_entity_type,
    get_initial_cumulative_value,
    get_cumulative_value_on,
    list_available_dates,
    calculate_absolute_return,
    compute_difference,
)

###############################################################################
# 🛠️  Tool wrappers – every argument must appear under an "Args:" section   #
###############################################################################


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return the canonical names of *all* entities stored in the database.

    Args:
    Returns:
        A list of canonical entity names sorted alphabetically.
    """

    return list_all_entities()


@_make_tool
def list_known_aliases_tool(entity_or_alias: Optional[str] = None) -> Dict[str, str]:
    """Return a mapping of *alias → canonical_name*.

    Args:
        entity_or_alias: If provided, restrict the mapping to aliases that
            resolve **to** or **from** this string (case-insensitive). If
            ``None`` the complete alias map is returned.
    Returns:
        Dictionary whose keys are aliases and whose values are canonical names.
    """

    return list_known_aliases(entity_or_alias)


@_make_tool
def resolve_to_canonical_tool(name: str) -> str:
    """Resolve any alias (or canonical string) to its canonical form.

    Args:
        name: A candidate alias such as ``"UPS"`` **or** an already-canonical
            string such as ``"united parcel service inc."``.
    Returns:
        The canonical entity name as stored in the DB.
    """

    return resolve_to_canonical(name)


@_make_tool
def get_entity_type_tool(canonical_name: str) -> str:
    """Return the *type* of an entity (e.g. ``"company"``, ``"index"``).

    Args:
        canonical_name: The canonical entity name for which the type is
            requested.
    Returns:
        Lower-case string describing the entity type.
    """

    return get_entity_type(canonical_name)


@_make_tool
def get_initial_cumulative_value_tool(canonical_name: str) -> Tuple[str, float]:
    """Return the earliest measurement date and value for an entity.

    Args:
        canonical_name: Canonical entity name.
    Returns:
        A tuple ``(date_iso, cumulative_value)`` where ``date_iso`` is the
        first period-end date on record and ``cumulative_value`` is the dollar
        amount recorded on that date.
    """

    return get_initial_cumulative_value(canonical_name)


@_make_tool
def get_cumulative_value_on_tool(canonical_name: str, date_iso: str) -> float:
    """Return the cumulative value for an entity on a specific date.

    Args:
        canonical_name: Canonical entity name.
        date_iso: Target date in ISO format (``YYYY-MM-DD``).
    Returns:
        Floating-point cumulative value (what $100 grew to by *date_iso*).
    """

    return get_cumulative_value_on(canonical_name, date_iso)


@_make_tool
def list_available_dates_tool(canonical_name: str) -> List[str]:
    """List every measurement date available for an entity.

    Args:
        canonical_name: Canonical entity name.
    Returns:
        List of ISO-formatted dates sorted chronologically.
    """

    return list_available_dates(canonical_name)


@_make_tool
def calculate_absolute_return_tool(initial_value: float, final_value: float) -> float:
    """Convert initial/final dollar values to an absolute return (Δ$).

    Args:
        initial_value: Dollar value at the start date (usually 100.0).
        final_value: Dollar value at the end date.
    Returns:
        The arithmetic difference ``final_value − initial_value`` which, given
        the $100 base, is numerically equal to the percentage-point return.
    """

    return calculate_absolute_return(initial_value, final_value)


@_make_tool
def compute_difference_tool(a: float, b: float) -> float:
    """Return the arithmetic difference between two numbers.

    Args:
        a: Minuend (the first number).
        b: Subtrahend (the number to subtract from *a*).
    Returns:
        The value ``a − b``.
    """

    return compute_difference(a, b)

###############################################################################
# List of tools exported for consumption by *agent_runner.py*                #
###############################################################################

TOOLS = [
    list_all_entities_tool,
    list_known_aliases_tool,
    resolve_to_canonical_tool,
    get_entity_type_tool,
    get_initial_cumulative_value_tool,
    get_cumulative_value_on_tool,
    list_available_dates_tool,
    calculate_absolute_return_tool,
    compute_difference_tool,
]
