from __future__ import annotations

"""tool_proxy.py – wraps low-level helpers from tools_augmented.py into
JSON-callable tools understood by *smolagents*.

Every wrapper is decorated with `@_make_tool`, thereby exposing a JSON schema
that the LLM can invoke via the Tool-Calling API.  The underlying business
logic lives in tools_augmented.py – this file only glues those helpers to the
agent-runner.
"""

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the low-level helpers that actually talk to the synthetic DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_regions,
    get_region_id,
    get_consumer_packaging_sales_raw,
    convert_unit_to_millions,
    convert_currency_to_usd,
    # ---- noise / distraction helpers -----------------------------------
    get_industrial_packaging_sales,
    list_currencies,
)

###############################################################################
# Primary tools (needed for the optimal reasoning chain)                      #
###############################################################################


@_make_tool
def list_available_regions_tool() -> List[str]:
    """Return human-readable region names present in the DB.

    Examples: ["North America", "Europe", ...].
    """

    return list_available_regions()


@_make_tool
def get_region_id_tool(region_name: str) -> int:
    """Translate *region_name* into its numeric *region_id*.

    Args:
        region_name: Region as returned by `list_available_regions_tool`.
    Returns:
        Internal integer identifier used inside the database.
    """

    return get_region_id(region_name)


@_make_tool
def get_consumer_packaging_sales_raw_tool(region_id: int, year: int) -> Tuple[float, str, str]:
    """Fetch the raw consumer-packaging sales record for a (region, year).

    Args:
        region_id: Integer obtained via `get_region_id_tool`.
        year: Fiscal year (e.g., 2011).
    Returns:
        Tuple amount, unit ("million"/"billion"), currency_code (ISO).
    """

    return get_consumer_packaging_sales_raw(region_id, year)


@_make_tool
def convert_unit_to_millions_tool(amount: float, unit: str) -> float:
    """Convert *amount* expressed in *unit* into millions.

    Args:
        amount: Numeric value to convert.
        unit: Either "million" or "billion" (case-insensitive).
    Returns:
        Value re-expressed in millions (no currency conversion).
    """

    return convert_unit_to_millions(amount, unit)


@_make_tool
def convert_currency_to_usd_tool(value: float, currency_code: str, year: int) -> float:
    """Convert *value* (in millions of `currency_code`) into millions of USD.

    Args:
        value: Monetary amount already in millions.
        currency_code: Source currency (ISO code).
        year: Fiscal year whose exchange rate should be applied.
    Returns:
        Equivalent amount in millions of USD.
    """

    return convert_currency_to_usd(value, currency_code, year)

###############################################################################
# Noise / supplementary tools (not required for best plan)                    #
###############################################################################


@_make_tool
def get_industrial_packaging_sales_tool(region_name: str, year: int) -> Dict[str, float]:
    """Retrieve industrial-packaging sales (distractor).

    Args:
        region_name: Human-readable region name.
        year: Fiscal year.
    Returns:
        Dictionary with key ``sales_millions_usd`` or empty dict if unavailable.
    """

    return get_industrial_packaging_sales(region_name, year)


@_make_tool
def list_currencies_tool() -> List[str]:
    """List ISO currency codes defined in the database (helper/noise)."""

    return list_currencies()


###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_available_regions_tool,
    get_region_id_tool,
    get_consumer_packaging_sales_raw_tool,
    convert_unit_to_millions_tool,
    convert_currency_to_usd_tool,
    # ---- noise -------------------------------------------------------------
    get_industrial_packaging_sales_tool,
    list_currencies_tool,
]