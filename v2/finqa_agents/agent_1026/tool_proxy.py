from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the business-logic helpers defined in *tools_augmented.py* as
*smolagents* tools so they can be consumed by ``agent_runner.py``.

Each helper is wrapped with the ``@smolagents.tools.tool`` decorator which
converts a plain Python callable into a `smolagents.Tool` instance that knows
its JSON schema, making it invokable by an LLM.

The list `TOOLS` exported at the bottom is exactly what `agent_runner.py`
imports and passes to the ``ToolCallingAgent``.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id_by_name,
    list_lease_ids,
    get_lease_payment_amount,
    get_all_payments_for_lease,
    # --- noise / distractor helpers -----------------------------------------
    get_total_pension_expense,
    get_legal_reserve_by_type,
)

# ---------------------------------------------------------------------------
# Core helpers wrapped as smolagents tools
# ---------------------------------------------------------------------------


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Return the internal *company_id* for the supplied *company_name*.

    Args:
        company_name: Exact company name as stored in the database (e.g.
            "Analog Devices, Inc.").

    Returns:
        Integer primary-key identifier of the company.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def list_lease_ids_tool(company_id: int, lease_type: str = "operating") -> List[int]:
    """List lease-contract IDs for a company and lease type.

    Args:
        company_id: Numerical identifier of the company obtained via
            ``get_company_id_by_name_tool``.
        lease_type: Lease type filter ("operating", "capital", etc.). Defaults
            to "operating".

    Returns:
        A list of integer ``lease_id`` values that satisfy the filter.
    """

    return list_lease_ids(company_id, lease_type)


@_make_tool
def get_lease_payment_amount_tool(lease_id: int, year_offset: int) -> int:
    """Retrieve the scheduled payment amount for one lease/year combination.

    Args:
        lease_id: Identifier of the lease contract.
        year_offset: Offset year where 1 = first fiscal year after the
            reporting date and 6 = payments due *after* five years.

    Returns:
        Payment amount in **whole U.S. dollars**.
    """

    return get_lease_payment_amount(lease_id, year_offset)


@_make_tool
def get_all_payments_for_lease_tool(lease_id: int) -> Dict[int, int]:
    """Return the full payment schedule for a lease as a mapping.

    Args:
        lease_id: Identifier of the lease contract whose schedule is
            requested.

    Returns:
        A dictionary mapping ``year_offset`` (1-6) to ``amount_usd``.
    """

    return get_all_payments_for_lease(lease_id)


# -------------------------- Distractor helpers -----------------------------


@_make_tool
def get_total_pension_expense_tool(company_id: int) -> int:
    """Return the sum of pension expenses for the company (*noise tool*).

    Args:
        company_id: Primary-key identifier of the company.

    Returns:
        Total pension expense in whole dollars.
    """

    return get_total_pension_expense(company_id)


@_make_tool
def get_legal_reserve_by_type_tool(company_id: int, claim_type: str) -> int:
    """Return the legal-reserve amount for a specific claim type (*noise tool*).

    Args:
        company_id: Primary-key identifier of the company.
        claim_type: Type of claim (e.g., "patent", "contract", "environment").

    Returns:
        Reserve amount in whole dollars.
    """

    return get_legal_reserve_by_type(company_id, claim_type)


# ---------------------------------------------------------------------------
# Registry expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id_by_name_tool,
    list_lease_ids_tool,
    get_lease_payment_amount_tool,
    get_all_payments_for_lease_tool,
    # noise helpers ----------------------------------------------------------
    get_total_pension_expense_tool,
    get_legal_reserve_by_type_tool,
]
