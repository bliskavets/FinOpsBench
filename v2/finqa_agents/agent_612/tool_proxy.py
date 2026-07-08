from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes the domain-specific helpers implemented
in ``tools_augmented.py`` as *smolagents* Tool objects.  The agent_runner.py
script merely expects a module-level variable named **TOOLS** which is a list
of such Tool objects.

Keeping this file tiny avoids code-duplication while still giving end-users a
stable import surface that matches the public API described in the system
prompt.
"""

from typing import List, Dict, Optional, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain functions -------------------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_commodities,
    get_commodity_details,
    list_commodities_by_category,
    list_metrics_for_commodity_year,
    get_yearly_metric_value,
    get_yearly_average_price,
    get_monthly_average_price,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Wrap each function with @_make_tool so that *smolagents* can build the JSON
# schema that underlies the function-calling interface.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_commodities_tool() -> List[str]:
    """Return every commodity name stored in the database.

    Returns:
        List[str]: A lexicographically-sorted list of commodity names.
    """

    return list_all_commodities()


@_make_tool
def get_commodity_details_tool(name: str) -> Dict[str, Optional[str]]:
    """Retrieve metadata for a specific commodity.

    Args:
        name (str): Human-readable name of the commodity (e.g. "WTI Oil").

    Returns:
        Dict[str, Optional[str]]: Keys ``id``, ``name``, ``category`` and
        ``unit``.
    """

    return get_commodity_details(name)


@_make_tool
def list_commodities_by_category_tool(category: str) -> List[str]:
    """List commodities that belong to a particular category.

    Args:
        category (str): Category label (case-insensitive), e.g. "Crude Oil".

    Returns:
        List[str]: Commodity names that fall under the given category.
    """

    return list_commodities_by_category(category)


@_make_tool
def list_metrics_for_commodity_year_tool(name_or_id: Union[int, str], year: int) -> List[str]:
    """Return which yearly metrics exist for a commodity in a specific year.

    Args:
        name_or_id (Union[int, str]): Commodity *id* (int) or *name* (str).
        year (int): Calendar year to inspect, e.g. ``2017``.

    Returns:
        List[str]: Metric labels such as ``["average", "high", "low"]``.
    """

    return list_metrics_for_commodity_year(name_or_id, year)


@_make_tool
def get_yearly_metric_value_tool(
    name_or_id: Union[int, str],
    year: int,
    metric: str,
) -> Optional[float]:
    """Fetch the numeric value for (commodity, year, metric).

    Args:
        name_or_id (Union[int, str]): Commodity identifier.
        year (int): Calendar year, e.g. 2017.
        metric (str): Metric label (case-insensitive), e.g. "average".

    Returns:
        Optional[float]: Stored value or ``None`` if unavailable.
    """

    return get_yearly_metric_value(name_or_id, year, metric)


@_make_tool
def get_yearly_average_price_tool(name_or_id: Union[int, str], year: int) -> Optional[float]:
    """Convenience wrapper returning the **average** yearly price.

    Args:
        name_or_id (Union[int, str]): Commodity identifier.
        year (int): Calendar year of interest.

    Returns:
        Optional[float]: Average yearly price or ``None``.
    """

    return get_yearly_average_price(name_or_id, year)


@_make_tool
def get_monthly_average_price_tool(
    name_or_id: Union[int, str],
    year: int,
    month: int,
) -> Optional[float]:
    """Return the stored average price for a given month.

    Args:
        name_or_id (Union[int, str]): Commodity identifier.
        year (int): Calendar year.
        month (int): Month number (1–12).

    Returns:
        Optional[float]: Average price for the month or ``None``.
    """

    return get_monthly_average_price(name_or_id, year, month)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Compute *part / whole × 100* and return as a percentage string.

    Args:
        part (float): Numerator.
        whole (float): Denominator (must not be zero).
        precision (int, optional): Decimal places. Defaults to 2.

    Returns:
        str: Formatted percentage string, e.g. "12.34%".
    """

    return calculate_percentage(part, whole, precision)


# ---------------------------------------------------------------------------
# Public export – the exact list that agent_runner.py expects
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_commodities_tool,
    get_commodity_details_tool,
    list_commodities_by_category_tool,
    list_metrics_for_commodity_year_tool,
    get_yearly_metric_value_tool,
    get_yearly_average_price_tool,
    get_monthly_average_price_tool,
    calculate_percentage_tool,
]