from __future__ import annotations

"""
tool_proxy.py
-------------
A *smolagents*-compatible bridge that exposes the domain-specific helper
functions contained in *tools_augmented.py* as callable *Tool* objects.  The
`agent_runner.py` script imports the `TOOLS` list defined here and feeds it to
`ToolCallingAgent`.

Each function is wrapped with the `@smolagents.tools.tool` decorator so that it
carries the metadata required for structured tool invocation by the agent.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore – provided at runtime

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (unwrapped)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_commitment_type_names,
    resolve_commitment_type_id,
    list_all_year_bucket_labels,
    resolve_year_bucket_id,
    fetch_commitment_amount_by_ids,
    get_total_amount_for_commitment_type,
    get_commitment_amount,
    get_random_finance_quote,
)

# ---------------------------------------------------------------------------
# Thin wrappers – each decorated with @_make_tool
# ---------------------------------------------------------------------------


@_make_tool
def list_all_commitment_type_names_tool() -> List[str]:
    """Return every commitment-type name present in the database."""

    return list_all_commitment_type_names()


@_make_tool
def resolve_commitment_type_id_tool(name: str) -> Optional[int]:
    """Translate a commitment-type *name* into its surrogate key (case-insensitive).

    Args:
        name: Human-readable commitment-type label (e.g., "operating leases").
    Returns:
        Integer ID of the commitment type, or **None** if not found.
    """

    return resolve_commitment_type_id(name)


@_make_tool
def list_all_year_bucket_labels_tool() -> List[str]:
    """List every temporal bucket label in the database (chronological order)."""

    return list_all_year_bucket_labels()


@_make_tool
def resolve_year_bucket_id_tool(label: str) -> Optional[int]:
    """Resolve a year-bucket *label* (e.g., "2019", "thereafter") to its ID.

    Args:
        label: Bucket label to resolve.
    Returns:
        Integer ID or **None** if the label is unknown.
    """

    return resolve_year_bucket_id(label)


@_make_tool
def fetch_commitment_amount_by_ids_tool(commitment_type_id: int, year_bucket_id: int) -> Optional[float]:
    """Fetch the monetary amount (millions USD) for the given foreign-key pair.

    Args:
        commitment_type_id: Result of *resolve_commitment_type_id_tool*.
        year_bucket_id:     Result of *resolve_year_bucket_id_tool*.
    Returns:
        Amount in millions of USD, or **None** if no record exists.
    """

    return fetch_commitment_amount_by_ids(commitment_type_id, year_bucket_id)


@_make_tool
def get_total_amount_for_commitment_type_tool(name: str) -> Optional[float]:
    """Return the sum of all buckets for the specified commitment type.

    Args:
        name: Commitment-type label.
    Returns:
        Aggregate amount (millions USD) or **None** if the type is unknown.
    """

    return get_total_amount_for_commitment_type(name)


@_make_tool
def get_commitment_amount_tool(name: str, label: str) -> Optional[float]:
    """Convenience wrapper retrieving the amount for (*name*, *label*) in one call.

    Args:
        name:  Commitment-type label.
        label: Year-bucket label.
    Returns:
        Amount in millions USD or **None** if absent.
    """

    return get_commitment_amount(name, label)


@_make_tool
def get_random_finance_quote_tool() -> str:
    """Return a random motivational finance quote (purely decorative)."""

    return get_random_finance_quote()

# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_commitment_type_names_tool,
    resolve_commitment_type_id_tool,
    list_all_year_bucket_labels_tool,
    resolve_year_bucket_id_tool,
    fetch_commitment_amount_by_ids_tool,
    get_total_amount_for_commitment_type_tool,
    get_commitment_amount_tool,
    get_random_finance_quote_tool,
]
