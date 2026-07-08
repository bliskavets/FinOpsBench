from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in *tools_augmented.py* as
`smolagents` Tool objects.  Each wrapper below is decorated with
`@_make_tool`, which converts the plain Python function into a *smolagents*
`Tool` instance whose JSON schema is auto-generated from the docstring.

⚠️  NOTE – The *smolagents* parser expects **Google-style** docstrings where
    every parameter mentioned in the signature is documented under an `Args:`
    section.  The first attempt used NumPy-style docstrings and therefore
    failed.  This revision switches to Google-style so that the schema can be
    produced successfully.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually query the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reinsurance_agreements,
    get_agreement_perils,
    get_agreement_total_coverage_thousand,
    list_regions_covered_by_agreement,
    find_agreements_with_peril,
)

##############################################################################
# Core tools – exactly the ones advertised in the system-prompt             #
##############################################################################


@_make_tool
def list_reinsurance_agreements_tool(
    year: Optional[int] = None, *, collateralized: Optional[bool] = None
) -> List[Dict]:
    """Return basic metadata for reinsurance agreements.

    Args:
        year: Calendar year to filter by (e.g. ``2014``).  If *None*, no year
            filter is applied and agreements from all years are returned.
        collateralized: When supplied, limits the result set to contracts
            whose ``is_collateralized`` column matches the boolean value.

    Returns:
        A list of dictionaries.  Each dictionary contains the keys
        ``id``, ``agreement_date`` and ``agreement_name``.
    """

    return list_reinsurance_agreements(year=year, collateralized=collateralized)


@_make_tool
def get_agreement_perils_tool(agreement_id: int) -> List[str]:
    """Return the peril types covered by a single agreement.

    Args:
        agreement_id: Numeric identifier of the contract (obtained from
            :pyfunc:`list_reinsurance_agreements_tool`).

    Returns:
        A list of peril strings such as ``["named storm", "earthquake"]``.
    """

    return get_agreement_perils(agreement_id)


@_make_tool
def get_agreement_total_coverage_thousand_tool(agreement_id: int) -> int:
    """Return the *total* catastrophe coverage for an agreement.

    Args:
        agreement_id: Identifier of the contract (from
            :pyfunc:`list_reinsurance_agreements_tool`).

    Returns:
        The coverage amount in **thousands of US dollars**.
    """

    return get_agreement_total_coverage_thousand(agreement_id)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – included for interface completeness   #
# ---------------------------------------------------------------------------


@_make_tool
def list_regions_covered_by_agreement_tool(agreement_id: int) -> List[str]:
    """List the geographic regions covered by an agreement.

    Args:
        agreement_id: Contract ID obtained from
            :pyfunc:`list_reinsurance_agreements_tool`.

    Returns:
        A list of region strings, e.g. ``["southeast usa", "puerto rico"]``.
    """

    return list_regions_covered_by_agreement(agreement_id)


@_make_tool
def find_agreements_with_peril_tool(peril: str, year: Optional[int] = None) -> List[int]:
    """Find agreements that include a given peril type.

    Args:
        peril: Peril to search for (case-insensitive), e.g. ``"named storm"``.
        year: Optional calendar year to narrow the search.  If *None*, all
            years are considered.

    Returns:
        A list of agreement IDs that satisfy the criteria.
    """

    return find_agreements_with_peril(peril, year)


##############################################################################
# Public interface expected by *agent_runner.py*                            #
##############################################################################

TOOLS = [
    list_reinsurance_agreements_tool,
    get_agreement_perils_tool,
    get_agreement_total_coverage_thousand_tool,
    list_regions_covered_by_agreement_tool,
    find_agreements_with_peril_tool,
]
