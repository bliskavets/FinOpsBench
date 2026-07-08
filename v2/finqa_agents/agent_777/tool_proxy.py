from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes the helper functions defined in
``tools_augmented.py`` as *smolagents*-compatible tools.  The
``agent_runner.py`` script imports the list named ``TOOLS`` from this file and
feeds it to a ``ToolCallingAgent``.

Each helper is wrapped with the ``@smolagents.tools.tool`` decorator so that
it can be invoked by name from within an LLM conversation.
"""

from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Domain-level helper implementations (already written).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_commodities,
    get_commodity_id_by_name,
    list_price_sources,
    get_most_reliable_source,
    get_annual_average_price,
    calculate_percentage,
    get_daily_spot_price,
)

# ``tool`` is the decorator that marks a normal Python function as an
# LLM-callable Tool for *smolagents*.
from smolagents.tools import tool as _make_tool

###############################################################################
# Tool wrappers
###############################################################################

@_make_tool
def list_all_commodities_tool() -> List[str]:
    """Return every commodity that is tracked in the database.

    Returns:
        List[str]: Alphabetically sorted commodity names such as
            ``["BRENT_OIL", "NATURAL_GAS", "WTI_OIL"]``.
    """

    return list_all_commodities()


@_make_tool
def get_commodity_id_by_name_tool(name: str) -> Optional[int]:
    """Translate a commodity *name* to its internal numeric identifier.

    Args:
        name (str): Exact commodity name (e.g. ``"WTI_OIL"``).

    Returns:
        Optional[int]: Primary-key ID if the commodity exists, otherwise
        ``None``.
    """

    return get_commodity_id_by_name(name)


@_make_tool
def list_price_sources_tool() -> List[Tuple[str, float]]:
    """List all price data sources together with their reliability scores.

    Returns:
        List[Tuple[str, float]]: E.g. ``[("EIA_SPOT", 0.95), ("REUTERS", 0.85)]``
    """

    return list_price_sources()


@_make_tool
def get_most_reliable_source_tool() -> Optional[str]:
    """Return the *name* of the most reliable price source available.

    Returns:
        Optional[str]: Source name, e.g. ``"EIA_SPOT"``.
    """

    return get_most_reliable_source()


@_make_tool
def get_annual_average_price_tool(
    commodity_name: str,
    year: int,
    source_name: Optional[str] = None,
) -> Optional[float]:
    """Fetch the annual-average price for a given commodity and year.

    Args:
        commodity_name (str): Human-readable name, e.g. ``"NATURAL_GAS"``.
        year (int): Four-digit fiscal year, e.g. ``2017``.
        source_name (Optional[str], optional): Specific data source.  If
            ``None`` the most reliable source will be selected automatically.

    Returns:
        Optional[float]: Price value if available, else ``None``.
    """

    return get_annual_average_price(commodity_name, year, source_name=source_name)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> str:
    """Compute *part* as a percentage of *whole* and format it.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value (must not be zero).
        decimals (int, optional): Decimal places to include. Defaults to ``2``.

    Returns:
        str: Formatted percentage string, e.g. ``"5.89%"``.
    """

    return calculate_percentage(part, whole, decimals=decimals)


@_make_tool
def get_daily_spot_price_tool(
    commodity_name: str,
    iso_date: str,
    source_name: Optional[str] = None,
) -> Optional[float]:
    """Retrieve a single day's *spot* price for a commodity.

    Args:
        commodity_name (str): Commodity name, e.g. ``"WTI_OIL"``.
        iso_date (str): Date in ISO «YYYY-MM-DD» format.
        source_name (Optional[str], optional): Preferred data source.  Defaults
            to the first source alphabetically if ``None``.

    Returns:
        Optional[float]: The day's spot price, or ``None`` if not available.
    """

    return get_daily_spot_price(commodity_name, iso_date, source_name=source_name)


###############################################################################
# Public list consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_all_commodities_tool,
    get_commodity_id_by_name_tool,
    list_price_sources_tool,
    get_most_reliable_source_tool,
    get_annual_average_price_tool,
    calculate_percentage_tool,
    get_daily_spot_price_tool,
]