from __future__ import annotations

"""tool_proxy.py

Expose the domain-specific helper functions from *tools_augmented.py* as
smolagents-compatible tools so that **agent_runner.py** can import and use
them.  Every public function below is decorated with
``@smolagents.tools.tool`` which turns the plain Python callable into a
*Tool* object understood by the smolagents framework.  The resulting list
``TOOLS`` is what ``agent_runner.py`` expects.
"""

from typing import List, Dict, Optional, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_audits,
    get_audit_metadata,
    list_fin48_adjustments,
    calculate_total_fin48_release,
    list_interest_accruals,
    total_accrued_interest_for_audit,
    get_net_interest_penalty_for_year,
    get_tax_credit_carryforward,
)

###############################################################################
#                            Wrapped tool functions                           #
###############################################################################


@_make_tool
def list_audits_tool(
    jurisdiction: Optional[str] = None, *, settled_only: bool = False
) -> List[Dict[str, Any]]:
    """Retrieve basic metadata for tax audits.

    Args:
        jurisdiction (Optional[str]): If provided, only audits for this
            jurisdiction (e.g. ``"US Federal"``) are returned.  When *None*
            every jurisdiction is included.
        settled_only (bool): When *True* include only audits that already have
            a recorded *settled fiscal year*.  Defaults to *False* (include
            open audits as well).

    Returns:
        List[Dict[str, Any]]: Each dictionary contains keys
        ``audit_id, tax_year_start, tax_year_end, jurisdiction, description``
        and ``settled_fy``.
    """

    return list_audits(jurisdiction=jurisdiction, settled_only=settled_only)


@_make_tool
def get_audit_metadata_tool(audit_id: int) -> Optional[Dict[str, Any]]:
    """Return metadata for a single audit.

    Args:
        audit_id (int): Identifier of the audit as returned by
            :pyfunc:`list_audits_tool`.

    Returns:
        Optional[Dict[str, Any]]: Dictionary with the audit's metadata or
        *None* if the *audit_id* does not exist.
    """

    return get_audit_metadata(audit_id)


@_make_tool
def list_fin48_adjustments_tool(
    audit_id: int, *, adjustment_type: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Return granular FIN-48 reserve adjustments for an audit.

    Args:
        audit_id (int): Audit identifier.
        adjustment_type (Optional[str]): Filter by adjustment type – e.g.
            ``"release"`` or ``"add"``.  When *None* (default) no filtering is
            applied.

    Returns:
        List[Dict[str, Any]]: Each dict contains ``id, adjustment_dt,
        adjustment_type, amount_thousand``.
    """

    return list_fin48_adjustments(audit_id=audit_id, adjustment_type=adjustment_type)


@_make_tool
def calculate_total_fin48_release_tool(audit_id: int) -> Optional[int]:
    """Sum all FIN-48 *release* movements tied to an audit.

    Args:
        audit_id (int): Audit identifier.

    Returns:
        Optional[int]: Total FIN-48 reserve released (thousand USD) or *None*
        if no release rows exist.
    """

    return calculate_total_fin48_release(audit_id)


@_make_tool
def list_interest_accruals_tool(
    audit_id: int, *, interest_type: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Return detailed interest-accrual rows for an audit.

    Args:
        audit_id (int): Audit identifier.
        interest_type (Optional[str]): Filter by interest type, e.g.
            ``"accrued_interest_related"``.  When *None* (default) no filter is
            applied.

    Returns:
        List[Dict[str, Any]]: Each dict has ``id, accrual_dt, interest_type,
        amount_thousand``.
    """

    return list_interest_accruals(audit_id=audit_id, interest_type=interest_type)


@_make_tool
def total_accrued_interest_for_audit_tool(audit_id: int) -> Optional[int]:
    """Return the sum of accrued-interest rows for an audit.

    Args:
        audit_id (int): Audit identifier.

    Returns:
        Optional[int]: Total accrued interest (thousand USD) or *None* if no
        accrued-interest rows exist.
    """

    return total_accrued_interest_for_audit(audit_id)


@_make_tool
def get_net_interest_penalty_for_year_tool(year: int) -> Optional[int]:
    """Return the company-wide net interest & penalty amount for a fiscal year.

    Args:
        year (int): Fiscal year (e.g., 2010).

    Returns:
        Optional[int]: Signed amount (thousand USD).  A negative value denotes
        a *benefit* for the company.
    """

    return get_net_interest_penalty_for_year(year)


# A decoy helper – not needed for the optimal reasoning path ------------------
@_make_tool
def get_tax_credit_carryforward_tool(credit_type: str) -> Optional[int]:
    """Return the amount of a specific tax-credit carry-forward.

    Args:
        credit_type (str): Credit type, e.g. ``"foreign_tax"`` or ``"amt"``.

    Returns:
        Optional[int]: Amount available (thousand USD) or *None* if the credit
        type does not exist.
    """

    return get_tax_credit_carryforward(credit_type)


###############################################################################
#                                Public list                                  #
###############################################################################

TOOLS = [
    list_audits_tool,
    get_audit_metadata_tool,
    list_fin48_adjustments_tool,
    calculate_total_fin48_release_tool,
    list_interest_accruals_tool,
    total_accrued_interest_for_audit_tool,
    get_net_interest_penalty_for_year_tool,
    get_tax_credit_carryforward_tool,  # decoy
]
