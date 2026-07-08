from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
The *smolagents* runtime (`agent_runner.py`) imports this module and expects a
variable named ``TOOLS`` to be present.  ``TOOLS`` must be a list of
``@_make_tool``-decorated callables that the LLM agent can invoke.  Each tool
here is a very thin wrapper around the corresponding implementation residing
in *tools_augmented.py* – the wrappers exist only so that smolagents can parse
their Google-style docstrings and construct the JSON schema needed for tool
calling.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export the core domain logic from the augmented tools layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_facilities_with_loc_limit,
    get_raw_loc_limit,
    get_raw_outstanding_loc,
    get_fx_rate,
    convert_to_usd,
    calculate_percentage_available,
    # distraction helpers (optional – included for completeness)
    list_facilities_without_loc,
    get_total_credit_limit_usd,
)

###############################################################################
# 1. Essential tools explicitly mentioned in the agent system-prompt
###############################################################################

@_make_tool
def list_facilities_with_loc_limit_tool() -> List[str]:
    """Return all credit facilities that possess a letter-of-credit limit.

    Returns:
        List[str]: Canonical facility names that have an LOC sub-limit.
    """

    return list_facilities_with_loc_limit()


@_make_tool
def get_raw_loc_limit_tool(facility_name: str) -> Tuple[float, str]:
    """Fetch the latest LOC limit for *facility_name* active on/before 2007-12-31.

    Args:
        facility_name (str): Exact canonical name of the facility.

    Returns:
        Tuple[float, str]: ``(amount, currency)`` where *amount* is numeric and
        *currency* is the ISO code, e.g. ``("USD")`` or ``("EUR")``.
    """

    return get_raw_loc_limit(facility_name)


@_make_tool
def get_raw_outstanding_loc_tool(facility_name: str, report_date: str) -> Tuple[float, str]:
    """Return the outstanding LOC balance for a facility on *report_date*.

    Args:
        facility_name (str): Canonical facility name.
        report_date (str): ISO date string (YYYY-MM-DD) – usually "2007-12-31".

    Returns:
        Tuple[float, str]: ``(amount, currency)`` pair for the outstanding LOC.
    """

    return get_raw_outstanding_loc(facility_name, report_date)


@_make_tool
def get_fx_rate_tool(currency: str, fx_date: str) -> float:
    """Return the USD/FX spot rate for *currency* on *fx_date*.

    Args:
        currency (str): ISO currency code such as "EUR" or "USD".
        fx_date (str): ISO date string (YYYY-MM-DD).

    Returns:
        float: USD price of one unit of *currency* on the supplied date.
    """

    return get_fx_rate(currency, fx_date)


@_make_tool
def convert_to_usd_tool(amount: float, currency: str, fx_date: str) -> float:
    """Convert *amount* from *currency* into U.S. dollars.

    Args:
        amount (float): Monetary value denominated in *currency*.
        currency (str): ISO code of the currency.
        fx_date (str): Date used to select the FX rate (YYYY-MM-DD).

    Returns:
        float: USD equivalent of *amount*.
    """

    return convert_to_usd(amount, currency, fx_date)


@_make_tool
def calculate_percentage_available_tool(limit_usd: float, outstanding_usd: float) -> float:
    """Calculate the unused percentage of an LOC commitment.

    Args:
        limit_usd (float): Full LOC limit in USD.
        outstanding_usd (float): Portion already utilised (USD).

    Returns:
        float: Percentage (0–100) still available.
    """

    return calculate_percentage_available(limit_usd, outstanding_usd)

###############################################################################
# 2. Supplementary / distraction tools – not required for the optimal answer
###############################################################################

@_make_tool
def list_facilities_without_loc_tool() -> List[str]:
    """Return facilities that do *not* have an LOC sub-limit (distractor)."""

    return list_facilities_without_loc()


@_make_tool
def get_total_credit_limit_usd_tool(facility_name: str) -> float:
    """Return the *total* credit limit (USD) for the facility as of 2007-12-31.

    Args:
        facility_name (str): Canonical facility name.

    Returns:
        float: Total commitment converted to USD.
    """

    return get_total_credit_limit_usd(facility_name)

# ---------------------------------------------------------------------------
# Aggregate all tool callables in the order we prefer the agent to view them.
# ---------------------------------------------------------------------------

TOOLS = [
    # Essential
    list_facilities_with_loc_limit_tool,
    get_raw_loc_limit_tool,
    get_raw_outstanding_loc_tool,
    get_fx_rate_tool,
    convert_to_usd_tool,
    calculate_percentage_available_tool,
    # Optional / noise
    list_facilities_without_loc_tool,
    get_total_credit_limit_usd_tool,
]
