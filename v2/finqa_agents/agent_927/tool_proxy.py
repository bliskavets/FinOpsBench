from __future__ import annotations

"""Proxy module that exposes the *domain* functions found in ``tools_augmented``
via *smolagents*' ``@tool`` decorator so that they can be consumed by
``agent_runner.py``.

Every public function declared in ``tools_augmented.__all__`` gets a thin
wrapper that:
1. Preserves the original docstring (so the LLM can read what the tool does).
2. Delegates the actual work to the underlying implementation.

The decorated wrappers are collected into the ``TOOLS`` list which
``agent_runner.py`` imports and feeds into the ``ToolCallingAgent``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id_by_name,
    find_facility_ids,
    list_tranche_ids,
    get_tranche_commitment_millions,
    get_letter_of_credit_utilisation_millions,
    get_cash_borrowing_utilisation_millions,
    get_usd_fx_rate,
)

# ---------------------------------------------------------------------------
# Core tools – required to solve the scenario
# ---------------------------------------------------------------------------


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Return the internal company id for *company_name* (case-insensitive).

    Args:
        company_name: Official name of the company (e.g. "Entergy Texas").
    Returns:
        Unique integer id used inside the finance database, or ``None`` if the
        company cannot be found.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def find_facility_ids_tool(company_id: int, keyword: str) -> List[int]:
    """List ids of facilities that belong to *company_id* and whose description
    contains *keyword* (case-insensitive).

    Args:
        company_id: Integer id as returned by ``get_company_id_by_name``.
        keyword:    Sub-string that should appear in the facility description.
    Returns:
        A list of facility ids (empty when nothing matches).
    """

    return find_facility_ids(company_id, keyword)


@_make_tool
def list_tranche_ids_tool(facility_id: int) -> List[int]:
    """Return all tranche ids that make up *facility_id*.

    Args:
        facility_id: Identifier of a facility.
    Returns:
        List of tranche ids.  Should never be empty, but may be if data is
        missing.
    """

    return list_tranche_ids(facility_id)


@_make_tool
def get_tranche_commitment_millions_tool(tranche_id: int) -> Optional[float]:
    """Return the commitment amount (USD *millions*) for *tranche_id*.

    Args:
        tranche_id: Identifier obtained via ``list_tranche_ids``.
    Returns:
        Commitment expressed in millions of USD, or ``None`` if the tranche is
        not found.
    """

    return get_tranche_commitment_millions(tranche_id)


@_make_tool
def get_letter_of_credit_utilisation_millions_tool(tranche_id: int, utilisation_date: str) -> float:
    """Return letter-of-credit utilisation (USD *millions*) for *tranche_id* on
    *utilisation_date* (ISO YYYY-MM-DD).

    Args:
        tranche_id:        Tranche identifier.
        utilisation_date:  Date of interest in ISO format (YYYY-MM-DD).
    Returns:
        Aggregate LOC amount outstanding (0.0 if none).
    """

    return get_letter_of_credit_utilisation_millions(tranche_id, utilisation_date)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools – included for completeness
# ---------------------------------------------------------------------------


@_make_tool
def get_cash_borrowing_utilisation_millions_tool(tranche_id: int, utilisation_date: str) -> float:
    """Return *cash-borrowing* utilisation (USD *millions*) for the tranche on
    *utilisation_date*.

    Primarily a distractor – not required to answer the target question.

    Args:
        tranche_id:        Tranche identifier.
        utilisation_date:  ISO date string (YYYY-MM-DD).
    Returns:
        Cash-borrowing amount outstanding (may be 0.0).
    """

    return get_cash_borrowing_utilisation_millions(tranche_id, utilisation_date)


@_make_tool
def get_usd_fx_rate_tool(fx_date: str) -> float:
    """Return the USD / USD FX rate on *fx_date* (always 1.0 in this dataset).

    Included to mimic multi-currency environments; serves no purpose for the
    current utilisation calculation.

    Args:
        fx_date: ISO date string (YYYY-MM-DD).
    Returns:
        The FX rate (float).
    """

    return get_usd_fx_rate(fx_date)


# ---------------------------------------------------------------------------
# List consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id_by_name_tool,
    find_facility_ids_tool,
    list_tranche_ids_tool,
    get_tranche_commitment_millions_tool,
    get_letter_of_credit_utilisation_millions_tool,
    get_cash_borrowing_utilisation_millions_tool,
    get_usd_fx_rate_tool,
]
