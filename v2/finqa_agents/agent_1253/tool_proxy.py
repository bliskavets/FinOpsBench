from __future__ import annotations

"""A smolagents-compatible *tool proxy* that wraps the low-level helper
functions found in ``tools_augmented.py``.

Each wrapper is decorated with ``@smolagents.tools.tool`` so that the
smolagents library can automatically build a JSON schema for function
calling.  Docstrings follow the **Google style** that smolagents expects –
namely an ``Args:`` section where *every* parameter is documented and a
``Returns:`` section that describes the return type/meaning.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool  # type: ignore – provided by eval env

# ---------------------------------------------------------------------------
# Low-level helpers that actually query the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_space_types,
    get_policy_codes_by_space,
    get_min_max_lease_years_for_policy,
    get_renewal_range,
    list_policy_codes,
    get_financial_narrative,
)

# ---------------------------------------------------------------------------
# Public tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_space_types_tool() -> List[str]:
    """Return **all** lease space-type names stored in the database.

    Returns:
        A list of space-type names sorted alphabetically, e.g.
        ``["kiosk", "office", "retail", "warehouse"]``.
    """

    return list_space_types()


@_make_tool
def get_policy_codes_by_space_tool(space_type: str) -> List[str]:
    """Return the lease-policy code(s) associated with a given space type.

    Args:
        space_type: Name of the space type (case-insensitive), e.g. ``"retail"``.

    Returns:
        A list of policy codes linked to *space_type*.  Multiple codes may be
        returned if the space type is governed by more than one policy.
    """

    return get_policy_codes_by_space(space_type)


@_make_tool
def get_min_max_lease_years_for_policy_tool(policy_code: str) -> Tuple[int, int]:
    """Return the shortest and longest lease terms allowed by a policy.

    Args:
        policy_code: Lease-policy identifier such as ``"STD_RETL_2007"``.

    Returns:
        A tuple ``(min_years, max_years)`` giving the minimum and maximum lease
        duration, in years, permitted by the policy.
    """

    return get_min_max_lease_years_for_policy(policy_code)


# ------------------------ supplementary / distraction tools ------------------------


@_make_tool
def get_renewal_range_tool(policy_code: str) -> Optional[Tuple[int, int]]:
    """Return the allowable renewal-term range for a lease policy.

    Args:
        policy_code: Lease-policy identifier.

    Returns:
        ``(min_extra, max_extra)`` additional years permitted for renewals, or
        ``None`` if the policy defines no renewal option.
    """

    return get_renewal_range(policy_code)


@_make_tool
def list_policy_codes_tool() -> List[str]:
    """Return *all* lease-policy codes stored in the database.

    Returns:
        Every policy code present in the system (primarily noise for the target
        task).
    """

    return list_policy_codes()


@_make_tool
def get_financial_narrative_tool(year: int) -> Optional[str]:
    """Return the (fake) financial narrative stored for the specified year.

    Args:
        year: Fiscal year of interest.

    Returns:
        Narrative text if one exists, otherwise ``None``.
    """

    return get_financial_narrative(year)


# ---------------------------------------------------------------------------
# Public list of tools – imported by ``agent_runner.py``
# ---------------------------------------------------------------------------
TOOLS = [
    list_space_types_tool,
    get_policy_codes_by_space_tool,
    get_min_max_lease_years_for_policy_tool,
    # supplementary / decoy tools
    get_renewal_range_tool,
    list_policy_codes_tool,
    get_financial_narrative_tool,
]
