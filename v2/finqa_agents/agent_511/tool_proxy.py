from __future__ import annotations

"""tool_proxy.py – bridges the *raw* DB helper functions in tools_augmented.py
with HuggingFace’s *smolagents* tool-calling framework so that **agent_runner.py**
can import a ready-made TOOLS list.

For every public function in tools_augmented.py we create a thin wrapper that is
annotated with the `@_make_tool` decorator expected by *smolagents*.  The wrapper
signatures mirror the originals and simply forward the call.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic functions (the *real* implementation)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions,
    get_ownership_details,
    get_cash_consideration,
    list_acquisition_locations,
    compute_implied_total_value,
    list_sellers_by_year,
)

###############################################################################
# Tool definitions (thin wrappers)                                            #
###############################################################################

@_make_tool
def list_acquisitions_tool(month: int, year: int) -> List[Dict]:
    """Return acquisitions announced in the specified calendar month and year.

    Args:
        month: Calendar month (1 = January … 12 = December).
        year: Four-digit calendar year (e.g. 2010).

    Returns:
        A list with dicts containing ``id``, ``target`` and ``announce_date``.
    """
    return list_acquisitions(month, year)


@_make_tool
def get_ownership_details_tool(acquisition_id: int) -> Dict:
    """Fetch percent acquired and seller name for a single acquisition.

    Args:
        acquisition_id: Numeric primary-key of the acquisition row.

    Returns:
        Dict with keys ``percent_acquired`` (float) and ``seller`` (str).
    """
    return get_ownership_details(acquisition_id)


@_make_tool
def get_cash_consideration_tool(acquisition_id: int, convert_to_usd: bool = True) -> Dict:
    """Return the headline cash consideration for an acquisition.

    Args:
        acquisition_id: Acquisition identifier (int).
        convert_to_usd: When ``True`` (default) amounts not in USD are converted
            using a static FX look-up table embedded in tools_augmented.py.

    Returns:
        Dict with keys ``amount_millions`` (float) and ``currency`` (str).
    """
    return get_cash_consideration(acquisition_id, convert_to_usd=convert_to_usd)


@_make_tool
def list_acquisition_locations_tool(acquisition_id: int) -> List[str]:
    """List the geographic locations recorded for the acquisition.

    Args:
        acquisition_id: Primary-key of the acquisition row.

    Returns:
        A list of human-readable location strings ("Country, Region, City").
    """
    return list_acquisition_locations(acquisition_id)


@_make_tool
def compute_implied_total_value_tool(cash_consideration_musd: float, percent_acquired: float) -> float:
    """Compute the implied 100 % enterprise value for a transaction.

    Args:
        cash_consideration_musd: Cash paid for the stake (USD millions).
        percent_acquired: Equity stake acquired, e.g. 65.0 for 65 %.

    Returns:
        Implied value of the whole business in USD millions.
    """
    return compute_implied_total_value(cash_consideration_musd, percent_acquired)


@_make_tool
def list_sellers_by_year_tool(year: int) -> List[str]:
    """Return distinct seller names for acquisitions announced in a given year.

    Args:
        year: Four-digit calendar year (e.g. 2010).

    Returns:
        Alphabetically sorted list of seller names.
    """
    return list_sellers_by_year(year)


# ---------------------------------------------------------------------------
# The list consumed by agent_runner.py                                         
# ---------------------------------------------------------------------------
TOOLS = [
    list_acquisitions_tool,
    get_ownership_details_tool,
    get_cash_consideration_tool,
    list_acquisition_locations_tool,
    compute_implied_total_value_tool,
    list_sellers_by_year_tool,
]
