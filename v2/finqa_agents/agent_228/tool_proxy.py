from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------------------
Proxy module that exposes the finance-tax helper functions from
`tools_augmented.py` as **smolagents**-compatible callable tools.

Each public function below is a very thin wrapper around its domain-specific
counterpart.  The only purpose of the wrapper is to decorate it with
`@_make_tool`, which lets *smolagents* automatically derive the JSON schema
for the function parameters and makes the function discoverable by the
`ToolCallingAgent` used inside `agent_runner.py`.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_segments,
    get_segment_id,
    get_effective_tax_rate,
    list_jurisdictions_for_year,
    get_statutory_tax_rate,
    get_global_statutory_tax_rate,
    list_tax_adjustments,
    get_effective_tax_rate_overall,
)

###############################################################################
#                           Wrapper definitions                               #
###############################################################################

@_make_tool
def list_segments_tool() -> List[str]:
    """Return all operating-segment names that possess effective-tax-rate data."""

    return list_segments()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a segment name into its internal numeric identifier.

    Args:
        segment_name: Human-readable segment name – e.g. "international".

    Returns:
        Integer `segment_id` used inside the SQLite database.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_effective_tax_rate_tool(year: int, segment_name: str) -> float:
    """Fetch the effective tax rate for a given fiscal *year* and *segment*.

    Args:
        year:         Fiscal year (e.g. 2017).
        segment_name: Operating segment name (e.g. "international").

    Returns:
        Effective tax rate expressed as a float percentage.
    """

    return get_effective_tax_rate(year, segment_name)


@_make_tool
def list_jurisdictions_for_year_tool(year: int) -> List[str]:
    """List jurisdictions that have statutory-tax-rate data recorded for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        List of jurisdiction names (strings).
    """

    return list_jurisdictions_for_year(year)


@_make_tool
def get_statutory_tax_rate_tool(year: int, jurisdiction: str) -> float:
    """Retrieve the statutory tax rate for a given jurisdiction and year.

    Args:
        year:         Fiscal year (e.g. 2017).
        jurisdiction: Jurisdiction name (e.g. "global").

    Returns:
        Statutory tax rate as a float percentage.
    """

    return get_statutory_tax_rate(year, jurisdiction)


@_make_tool
def get_global_statutory_tax_rate_tool(year: int) -> float:
    """Convenience wrapper that returns the statutory rate for jurisdiction "global".

    Args:
        year: Fiscal year (e.g. 2017).

    Returns:
        Global statutory tax rate as a float percentage.
    """

    return get_global_statutory_tax_rate(year)


# --------------------------- supplementary / noise ---------------------------

@_make_tool
def list_tax_adjustments_tool(year: int) -> List[Tuple[str, float]]:
    """Return (description, value) tuples for one-off tax adjustments in *year*.

    Args:
        year: Fiscal year.

    Returns:
        List of tuples containing (description, adjustment value).
    """

    return list_tax_adjustments(year)


@_make_tool
def get_effective_tax_rate_overall_tool(year: int) -> Optional[float]:
    """Return the company-wide overall effective tax rate, if available.

    Args:
        year: Fiscal year.

    Returns:
        Overall effective tax rate (float) or `None` if not present.
    """

    return get_effective_tax_rate_overall(year)

###############################################################################
#                               Tool registry                                 #
###############################################################################

TOOLS = [
    list_segments_tool,
    get_segment_id_tool,
    get_effective_tax_rate_tool,
    list_jurisdictions_for_year_tool,
    get_statutory_tax_rate_tool,
    get_global_statutory_tax_rate_tool,
    # Supplementary / distraction tools
    list_tax_adjustments_tool,
    get_effective_tax_rate_overall_tool,
]
