from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain helpers found in ``tools_augmented.py`` as **smolagents**
Tool objects so that *agent_runner.py* can import them via the public
``TOOLS`` list.

The wrappers do **not** add business logic – they merely decorate the helper
functions with ``@_make_tool`` so that smolagents can build the JSON schemas
needed for function calling.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-level helper functions (the real business logic) -------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_period_labels,
    get_asset_types_for_period,
    get_rent_obligation,
    get_sublease_income,
    calc_percentage,
    get_parent_company_guarantee,
    random_finance_tip,
)

###############################################################################
# Core tools required to solve the task                                       #
###############################################################################


@_make_tool
def list_period_labels_tool() -> List[str]:
    """Return all period labels present in the lease database.

    Returns:
        A list of period labels such as ["2008", "2009", …].
    """

    return list_period_labels()


@_make_tool
def get_asset_types_for_period_tool(period_label: str) -> List[str]:
    """Return the asset types that have *both* obligation and sub-lease data.

    Args:
        period_label: The period to inspect, for example "2008".

    Returns:
        A list of asset-type strings, e.g. ["office", "equipment"].
    """

    return get_asset_types_for_period(period_label)


@_make_tool
def get_rent_obligation_tool(period_label: str, asset_type: Optional[str] = None) -> float:
    """Fetch rent obligations for a period.

    Args:
        period_label: Target period (e.g., "2008").
        asset_type: Optional asset type ("office", "equipment", …).  If
            omitted, the total across all asset types is returned.

    Returns:
        The rent obligation in *millions* of USD.
    """

    return get_rent_obligation(period_label, asset_type=asset_type)


@_make_tool
def get_sublease_income_tool(period_label: str, asset_type: Optional[str] = None) -> float:
    """Fetch the *absolute* sub-lease rental income for a period.

    Args:
        period_label: Target period (e.g., "2008").
        asset_type: Optional asset type.  If omitted, the total across all
            asset types is returned.

    Returns:
        The sub-lease rental income in *millions* of USD.
    """

    return get_sublease_income(period_label, asset_type=asset_type)


@_make_tool
def calc_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Return `part / whole` formatted as a percentage string.

    Args:
        part: Numerator.
        whole: Denominator.
        decimals: Number of decimal places to keep (default 1).

    Returns:
        A human-readable percentage such as "12.6%".
    """

    return calc_percentage(part, whole, decimals=decimals)

###############################################################################
# Supplementary / distraction tools – not required for the optimal reasoning  #
###############################################################################


@_make_tool
def get_parent_company_guarantee_tool(year: int) -> float:
    """Return the parent–company guarantee amount for a fiscal year (decoy).

    Args:
        year: Fiscal year, e.g. 2007.

    Returns:
        The guarantee amount in millions of USD.
    """

    return get_parent_company_guarantee(year)


@_make_tool
def random_finance_tip_tool() -> str:
    """Return a random trivia sentence about lease accounting (noise)."""

    return random_finance_tip()


###############################################################################
# Public tool registry                                                        #
###############################################################################

TOOLS = [
    list_period_labels_tool,
    get_asset_types_for_period_tool,
    get_rent_obligation_tool,
    get_sublease_income_tool,
    calc_percentage_tool,
    # Distraction helpers ---------------------------------------------------
    get_parent_company_guarantee_tool,
    random_finance_tip_tool,
]
