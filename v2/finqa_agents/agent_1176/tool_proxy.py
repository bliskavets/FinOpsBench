from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose *smolagents*-compatible wrappers around the helper functions defined
in ``tools_augmented.py``.

Each wrapper is decorated with ``@_make_tool`` so that SmolAgents can derive
a JSON schema from the function signature **and** the docstring.  The wrapped
objects are gathered into the list ``TOOLS`` that external scripts import.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_facilities_by_purpose,
    get_facility_principal_million,
    get_interest_terms,
    calculate_yearly_interest,
    list_all_borrowers,
    get_total_repayments_made,
)

###############################################################################
# Core tools – necessary for solving the benchmark task
###############################################################################


@_make_tool
def search_facilities_by_purpose_tool(
    keyword: str, *, include_inactive: bool = False
) -> List[Dict[str, Any]]:
    """Search facilities whose *purpose* contains ``keyword``.

    Args:
        keyword: Sub-string to look for inside the *purpose* column (case-insensitive).
        include_inactive: If ``False`` (default) only rows flagged *active* are
            returned.
    Returns:
        A list of dictionaries with keys ``id, borrower, purpose, currency,
        collateralised, active``.
    """

    return search_facilities_by_purpose(keyword, include_inactive=include_inactive)


@_make_tool
def get_facility_principal_million_tool(facility_id: int) -> float:
    """Return the original principal (in millions) for a facility.

    Args:
        facility_id: Primary-key identifier of the facility.
    Returns:
        Principal amount expressed in *millions* of the facility’s currency.
    """

    return get_facility_principal_million(facility_id)


@_make_tool
def get_interest_terms_tool(facility_id: int) -> Dict[str, Any]:
    """Retrieve the interest structure for a facility.

    Args:
        facility_id: Primary-key identifier of the facility.
    Returns:
        Dict with keys ``interest_type`` ("FIXED"/"FLOATING"), ``rate_percent``
        (float) and ``benchmark`` (str | None).
    """

    return get_interest_terms(facility_id)


@_make_tool
def calculate_yearly_interest_tool(principal_million: float, rate_percent: float) -> float:
    """Compute yearly interest income.

    Args:
        principal_million: Principal amount in millions of currency units.
        rate_percent: Annual interest rate (percent).
    Returns:
        Yearly interest income, in millions, rounded to one decimal place.
    """

    return calculate_yearly_interest(principal_million, rate_percent)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def list_all_borrowers_tool() -> List[str]:
    """Return the names of *all* borrowers in the synthetic database.

    Args:
    Returns:
        A list of borrower names sorted alphabetically.
    """

    return list_all_borrowers()


@_make_tool
def get_total_repayments_made_tool(facility_id: int) -> float:
    """Return the cumulative amount repaid on a facility.

    Args:
        facility_id: Primary-key identifier of the facility whose repayment
            history should be aggregated.
    Returns:
        Total repayments (in millions of the facility’s currency) made so far.
    """

    return get_total_repayments_made(facility_id)

###############################################################################
# Aggregate into the list expected by *agent_runner.py*
###############################################################################

TOOLS = [
    search_facilities_by_purpose_tool,
    get_facility_principal_million_tool,
    get_interest_terms_tool,
    calculate_yearly_interest_tool,
    list_all_borrowers_tool,
    get_total_repayments_made_tool,
]
