from __future__ import annotations

"""tool_proxy.py
=================
Expose the helper functions in ``tools_augmented.py`` as *smolagents* tools.

The *smolagents.tools.tool* decorator introspects the docstring to build a JSON
schema, therefore **every argument must be documented** under an ``Args:``
section (Google-style).  Failing to do so raises a
``DocstringParsingException`` – exactly what happened in the previous version.
This file adds the required docstring sections so that schema generation works
flawlessly.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw callables that perform the actual SQL queries / calculations.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments as _list_segments,
    get_segment_id as _get_segment_id,
    get_net_interest_income_managed as _get_net_interest_income_managed,
    get_net_interest_income_reported as _get_net_interest_income_reported,
    get_average_interest_earning_assets as _get_average_interest_earning_assets,
    get_exchange_rate as _get_exchange_rate,
    get_headlines as _get_headlines,
    firmwide_managed_nii as _firmwide_managed_nii,
    cib_markets_managed_nii as _cib_markets_managed_nii,
)

###############################################################################
# Wrapper definitions (1-to-1 mapping to the augmented tool-set)
###############################################################################

@_make_tool
def list_segments() -> List[str]:
    """Return all business-segment names stored in the synthetic DB.

    Args:
    Returns:
        A list of human-readable segment names ordered by their internal id.
    """

    return _list_segments()


@_make_tool
def get_segment_id(segment_name: str) -> int:
    """Translate *segment_name* into its numeric identifier.

    Args:
        segment_name: The exact business-segment label (e.g. ``"CIB Markets"``
            or ``"Firmwide"``).
    Returns:
        The integer ``id`` stored in the ``segments`` table for this name.
    """

    return _get_segment_id(segment_name)


@_make_tool
def get_net_interest_income_managed(year: int, segment_name: str) -> float:
    """Return managed-basis Net Interest Income for the requested segment.

    Args:
        year: Fiscal year (e.g. ``2016``).
        segment_name: Segment whose NII is required (e.g. ``"Firmwide"``).
    Returns:
        Net Interest Income on a *managed* basis, expressed in **USD millions**.
    """

    return _get_net_interest_income_managed(year, segment_name)


@_make_tool
def get_net_interest_income_reported(year: int, segment_name: str) -> float:
    """Return *reported-basis* Net Interest Income for the requested segment.

    Args:
        year: Fiscal year.
        segment_name: Segment name.
    Returns:
        Reported-basis Net Interest Income (USD millions).  Primarily included
        for completeness – it is not needed for the core percentage task.
    """

    return _get_net_interest_income_reported(year, segment_name)


@_make_tool
def get_average_interest_earning_assets(year: int, segment_name: str) -> float:
    """Return average interest-earning assets for a segment in the given year.

    Args:
        year: Fiscal year.
        segment_name: Segment name.
    Returns:
        Average interest-earning assets **in USD millions**.  This is an
        auxiliary metric and not required to compute the requested percentage.
    """

    return _get_average_interest_earning_assets(year, segment_name)


@_make_tool
def get_exchange_rate(currency: str) -> float:
    """Return the USD exchange-rate for *currency*.

    Args:
        currency: Three-letter ISO currency code such as ``"EUR"`` or ``"JPY"``
            (case-insensitive).
    Returns:
        Units of the *foreign* currency per 1 USD.  This tool is a distraction
        for the current task but is exposed for parity with the full toolkit.
    """

    return _get_exchange_rate(currency)


@_make_tool
def get_headlines(year: int) -> List[str]:
    """Return short corporate headlines stored for *year* (noise tool).

    Args:
        year: Fiscal year.
    Returns:
        A list of headline strings.
    """

    return _get_headlines(year)


@_make_tool
def firmwide_managed_nii(year: int) -> float:
    """Convenience wrapper for firm-wide managed-basis NII.

    Args:
        year: Fiscal year.
    Returns:
        Total firm-wide Net Interest Income (managed basis) in USD millions.
    """

    return _firmwide_managed_nii(year)


@_make_tool
def cib_markets_managed_nii(year: int) -> float:
    """Convenience wrapper for CIB-Markets managed-basis NII.

    Args:
        year: Fiscal year.
    Returns:
        Net Interest Income for the Corporate & Investment Bank **Markets**
        businesses on a managed basis (USD millions).
    """

    return _cib_markets_managed_nii(year)


###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_segments,
    get_segment_id,
    get_net_interest_income_managed,
    get_net_interest_income_reported,
    get_average_interest_earning_assets,
    get_exchange_rate,
    get_headlines,
    firmwide_managed_nii,
    cib_markets_managed_nii,
]
