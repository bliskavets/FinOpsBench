"""tool_proxy.py
--------------------------------------------------
Adapter layer that exposes the functions from ``tools_augmented.py`` as
*smolagents*-compatible tools.  Each public function is wrapped with the
``@_make_tool`` decorator so that HuggingFace's **smolagents** library can
infer a JSON schema for tool-calling.  The wrapped callables are collected
into the list ``TOOLS`` that is imported by ``agent_runner.py``.
"""
from __future__ import annotations

from typing import List, Any

# Domain-specific Python functions that actually hit the SQLite DB
from tools_augmented import (
    get_parent_guarantee_ids,
    get_guarantee_amount_by_id,
    get_guarantee_type_name,
    list_years_with_any_guarantees,
    total_subsidiary_guarantees,
    get_source_notes,
)

# Decorator supplied by smolagents that turns a plain function into a Tool obj
from smolagents.tools import tool as _make_tool  # type: ignore

###############################################################################
# Core wrappers – necessary for the optimal reasoning path                    #
###############################################################################

@_make_tool
def get_parent_guarantee_ids_tool(year: int) -> List[int]:
    """Return primary-key IDs of *parent-company* guarantees for a given year.

    Args:
        year: Fiscal year whose parent-company guarantees should be
              retrieved (e.g., ``2016``).
    Returns:
        A list of integer row IDs from the ``guarantees`` table where
        ``is_parent == 1``.
    """
    return get_parent_guarantee_ids(year)


@_make_tool
def get_guarantee_amount_by_id_tool(guarantee_id: int) -> float:
    """Fetch the monetary amount – in millions of USD – for a guarantee row.

    Args:
        guarantee_id: Primary-key ID within the ``guarantees`` table.
    Returns:
        The ``amount_mm`` value associated with ``guarantee_id``.  If the ID
        is missing, **0.0** is returned.
    """
    return get_guarantee_amount_by_id(guarantee_id)


@_make_tool
def get_guarantee_type_name_tool(guarantee_id: int) -> str:
    """Return the human-readable *type* of a given guarantee record.

    Args:
        guarantee_id: Primary-key ID within the ``guarantees`` table.
    Returns:
        A string such as ``"lease_obligations"`` or ``"credit_facilities"``.
    """
    return get_guarantee_type_name(guarantee_id)

###############################################################################
# Supplementary / distraction wrappers – not essential but provided for parity
###############################################################################

@_make_tool
def list_years_with_any_guarantees_tool() -> List[int]:
    """List every fiscal year for which *any* guarantee data exists.

    Args:
    Returns:
        An ordered list of distinct years present in the underlying database.
    """
    return list_years_with_any_guarantees()


@_make_tool
def total_subsidiary_guarantees_tool(year: int) -> float:
    """Aggregate guarantees issued *by subsidiaries* in a given year.

    Args:
        year: Fiscal year whose subsidiary-level guarantees should be summed
              (e.g., ``2016``).
    Returns:
        Total amount (float, in millions of USD) where ``is_parent == 0`` for
        the specified ``year``.
    """
    return total_subsidiary_guarantees(year)


@_make_tool
def get_source_notes_tool(guarantee_id: int) -> str:
    """Retrieve the descriptive note attached to a guarantee record.

    Args:
        guarantee_id: Primary-key ID within the ``guarantees`` table for which
                      the narrative should be fetched.
    Returns:
        Free-form text stored in ``guarantee_source.note``; empty string if no
        note is present.
    """
    return get_source_notes(guarantee_id)

###############################################################################
# Public registry consumed by agent_runner.py                                 #
###############################################################################

TOOLS: List[Any] = [
    get_parent_guarantee_ids_tool,
    get_guarantee_amount_by_id_tool,
    get_guarantee_type_name_tool,
    list_years_with_any_guarantees_tool,
    total_subsidiary_guarantees_tool,
    get_source_notes_tool,
]
