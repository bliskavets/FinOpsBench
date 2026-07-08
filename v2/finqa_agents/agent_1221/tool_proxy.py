from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the helper functions from *tools_augmented.py* as
callable *smolagents* tools.  `agent_runner.py` imports the symbol
``TOOLS`` defined below to obtain the list of tool objects.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helper functions coming from the domain-specific toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_period_id_by_exact_name,
    get_monthly_period_ids_for_quarter,
    get_shares_purchased_by_period_id,
    sum_shares_for_period_ids,
    calculate_percentage,
    # Optional / decoy helpers ------------------------------------------------
    get_average_price_for_period,
    list_all_quarterly_period_names,
)

###############################################################################
# 1.  Wrap every helper with a smolagents tool façade
###############################################################################


@_make_tool
def find_period_id_by_exact_name_tool(period_name: str) -> int:  # noqa: D401
    """Return the internal identifier of a reporting period.

    Args:
        period_name: Exact textual name of the period, e.g. ``"october 2010"``
            or ``"total fourth quarter 2010"``.

    Returns:
        The primary-key ``id`` (integer) corresponding to *period_name*.
    """
    return find_period_id_by_exact_name(period_name)


@_make_tool
def get_monthly_period_ids_for_quarter_tool(year: int, quarter_label: str) -> List[int]:  # noqa: D401,E501
    """Return the identifiers of the three months that make up a quarter.

    Args:
        year: Fiscal year (e.g. ``2010``).
        quarter_label: One of ``"first"``, ``"second"``, ``"third"`` or
            ``"fourth"``.

    Returns:
        A list with three integers – the *period_ids* for the constituent
        months in chronological order.
    """
    return get_monthly_period_ids_for_quarter(year, quarter_label)


@_make_tool
def get_shares_purchased_by_period_id_tool(period_id: int) -> int:  # noqa: D401
    """Fetch the number of shares repurchased during a period.

    Args:
        period_id: Primary-key identifier of the period.

    Returns:
        The ``shares_purchased`` value for that period (integer).
    """
    return get_shares_purchased_by_period_id(period_id)


@_make_tool
def sum_shares_for_period_ids_tool(period_ids: List[int]) -> int:  # noqa: D401
    """Aggregate share-repurchase numbers across several periods.

    Args:
        period_ids: A list of period identifiers.

    Returns:
        Combined ``shares_purchased`` total for all supplied *period_ids*.
    """
    return sum_shares_for_period_ids(period_ids)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:  # noqa: D401,E501
    """Compute ``part / whole`` as a formatted percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to include in the output.

    Returns:
        Percentage string such as ``"49.5%"``.
    """
    return calculate_percentage(part, whole, decimals)

# ---------------------------------------------------------------------------
# Optional / distracting helpers – provided for completeness
# ---------------------------------------------------------------------------


@_make_tool
def get_average_price_for_period_tool(period_name: str) -> float:  # noqa: D401
    """Return the average price paid per share for a period (decoy helper).

    Args:
        period_name: Exact textual name of the period.

    Returns:
        Average price paid per share *in USD*.
    """
    return get_average_price_for_period(period_name)


@_make_tool
def list_all_quarterly_period_names_tool(year: int) -> List[str]:  # noqa: D401
    """List the names of all quarterly periods for a given year (decoy helper).

    Args:
        year: Fiscal year (e.g. ``2010``).

    Returns:
        A list of human-readable quarter names for that year.
    """
    return list_all_quarterly_period_names(year)

###############################################################################
# 2.  Aggregate the wrapped callables into the TOOLS list
###############################################################################

TOOLS = [
    find_period_id_by_exact_name_tool,
    get_monthly_period_ids_for_quarter_tool,
    get_shares_purchased_by_period_id_tool,
    sum_shares_for_period_ids_tool,
    calculate_percentage_tool,
    # Decoys ---------------------------------------------------------------
    get_average_price_for_period_tool,
    list_all_quarterly_period_names_tool,
]

__all__: List[str] = ["TOOLS"]