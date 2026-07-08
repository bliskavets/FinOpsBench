from __future__ import annotations

"""tool_proxy.py – bridges *smolagents* with the domain-specific helpers.

This file exposes, via the @_make_tool decorator, the exact same helper
functions that live in *tools_augmented.py* so that *agent_runner.py* can load
and use them with a generic LLM-powered ToolCallingAgent.
"""

from pathlib import Path
from typing import List, Dict
import sqlite3

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Ensure the underlying SQLite DB exists BEFORE any tool is invoked.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_schema, seed_data  # type: ignore

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _maybe_create_db() -> None:
    """Create and seed the synthetic DB if it is missing.

    The call is **idempotent**: if the file already exists, nothing happens.
    """

    if _DB_PATH.exists():
        return

    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(_DB_PATH))
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


# Immediately create DB on module import so that subsequent tool calls work.
_maybe_create_db()

# ---------------------------------------------------------------------------
# Import the raw helper functions that we want to wrap.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisition_names,
    get_closed_year,
    list_price_component_types,
    get_price_component_amount_million,
    list_commitment_types,
    get_site_count,
    million_to_dollars,
    compute_unit_cost,
    format_cost_for_reporting,
    get_fx_rate,
    convert_usd_to_currency,
)

###############################################################################
# Wrapper functions decorated with @_make_tool                                #
###############################################################################


@_make_tool
def list_acquisition_names_tool() -> List[str]:
    """Return the names of every acquisition stored in the database.

    Returns:
        A list of acquisition names sorted alphabetically.
    """

    _maybe_create_db()
    return list_acquisition_names()


@_make_tool
def get_closed_year_tool(acquisition_name: str) -> int:
    """Return the financial closing year for the given acquisition.

    Args:
        acquisition_name: Exact name of the acquisition obtained from
            *list_acquisition_names_tool*.

    Returns:
        The year (integer) when the transaction was financially closed.
    """

    _maybe_create_db()
    return get_closed_year(acquisition_name)


@_make_tool
def list_price_component_types_tool(acquisition_name: str) -> List[str]:
    """List the different price component labels for an acquisition.

    Args:
        acquisition_name: Name of the acquisition.

    Returns:
        List of component labels (e.g. ``base_price``, ``contingent_consideration``).
    """

    _maybe_create_db()
    return list_price_component_types(acquisition_name)


@_make_tool
def get_price_component_amount_million_tool(acquisition_name: str, component_type: str) -> float:
    """Return the monetary amount (in millions USD) of one price component.

    Args:
        acquisition_name: Name of the acquisition.
        component_type: Component label such as ``base_price``.

    Returns:
        Amount in millions of US dollars.
    """

    _maybe_create_db()
    return get_price_component_amount_million(acquisition_name, component_type)


@_make_tool
def list_commitment_types_tool(acquisition_name: str) -> List[str]:
    """Return the commitment kinds recorded for an acquisition.

    Args:
        acquisition_name: Name of the acquisition.

    Returns:
        A list such as ["completed", "maximum"].
    """

    _maybe_create_db()
    return list_commitment_types(acquisition_name)


@_make_tool
def get_site_count_tool(acquisition_name: str, commitment_type: str) -> int:
    """Return the site/tower count for a given commitment type.

    Args:
        acquisition_name: Name of the acquisition.
        commitment_type: One commitment label (e.g. ``maximum``).

    Returns:
        Site count as integer.
    """

    _maybe_create_db()
    return get_site_count(acquisition_name, commitment_type)


@_make_tool
def million_to_dollars_tool(amount_million: float) -> float:
    """Convert an amount expressed in millions of USD to plain dollars.

    Args:
        amount_million: Amount in millions of dollars.

    Returns:
        Same amount in dollars.
    """

    return million_to_dollars(amount_million)


@_make_tool
def compute_unit_cost_tool(total_dollars: float, site_count: int) -> float:
    """Compute raw cost per tower in dollars.

    Args:
        total_dollars: Total consideration in dollars.
        site_count: Number of sites.

    Returns:
        Cost per tower in dollars (not yet formatted).
    """

    return compute_unit_cost(total_dollars, site_count)


@_make_tool
def format_cost_for_reporting_tool(unit_cost_dollars: float) -> int:
    """Apply the company reporting convention to a unit cost.

    The convention multiplies the cost by 10 and rounds to the nearest
    integer.

    Args:
        unit_cost_dollars: Raw unit cost in dollars.

    Returns:
        Integer value after formatting.
    """

    return format_cost_for_reporting(unit_cost_dollars)


# ---------------------  Distraction / FX related tools  --------------------


@_make_tool
def get_fx_rate_tool(currency: str, year: int) -> float:
    """Return the average USD exchange rate for a currency in a given year.

    Args:
        currency: ISO currency code (e.g. ``EUR``).
        year: Calendar year.

    Returns:
        Exchange rate expressed as USD per one unit of *currency*.
    """

    _maybe_create_db()
    return get_fx_rate(currency, year)


@_make_tool
def convert_usd_to_currency_tool(amount_usd: float, currency: str, year: int) -> float:
    """Convert a USD amount into the specified currency using stored FX data.

    Args:
        amount_usd: Amount in US dollars.
        currency: ISO currency code.
        year: Calendar year used to select the FX rate.

    Returns:
        Equivalent amount in the target currency.
    """

    _maybe_create_db()
    return convert_usd_to_currency(amount_usd, currency, year)


# ---------------------------------------------------------------------------
# Public list of tools consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_acquisition_names_tool,
    get_closed_year_tool,
    list_price_component_types_tool,
    get_price_component_amount_million_tool,
    list_commitment_types_tool,
    get_site_count_tool,
    million_to_dollars_tool,
    compute_unit_cost_tool,
    format_cost_for_reporting_tool,
    get_fx_rate_tool,
    convert_usd_to_currency_tool,
]
