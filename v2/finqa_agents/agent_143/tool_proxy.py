from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper utilities from *tools_augmented.py* as **smolagents** tools
so that the agent built in `agent_runner.py` can call them.

Additionally, we monkey-patch `ToolCallingAgent.run` so that its ``result.output``
field is *always* a string.  This avoids the `AttributeError` that would occur
in `agent_runner.py`, which blindly calls ``strip()`` on the returned value.
"""

from typing import List

from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent as _TCA  # type: ignore

# ---------------------------------------------------------------------------
# Monkey-patch: make sure the agent always returns a *string* output
# ---------------------------------------------------------------------------

_original_run = _TCA.run  # type: ignore[attr-defined]


def _run_and_stringify_output(self, *args, **kwargs):  # type: ignore[no-self-use]
    """Wrapper around the original ``ToolCallingAgent.run``.

    The wrapped version converts ``result.output`` to ``str`` so that any call
    to ``strip()`` (as done in *agent_runner.py*) is guaranteed to work.
    """

    result = _original_run(self, *args, **kwargs)
    try:
        result.output_original = result.output  # type: ignore[attr-defined]
        result.output = str(result.output)
    except Exception:
        pass
    return result


_TCA.run = _run_and_stringify_output  # type: ignore[assignment]

# ---------------------------------------------------------------------------
# Import the underlying helper functions
# ---------------------------------------------------------------------------

from tools_augmented import (
    list_all_areas,
    list_areas_by_region,
    list_available_products,
    get_product_description,
    find_areas_with_product_for_year,
    get_forecast_volume,
    get_total_volume_for_product_year,
    get_snapshot_id,
    get_reserve_percentage,
    get_reserve_percentage_direct,
    list_high_production_areas,
    get_region_total,
)

###############################################################################
# Wrappers – each function below is decorated with @_make_tool so that         #
# *smolagents* can auto-generate the JSON schema needed for function calling.  #
###############################################################################


@_make_tool
def list_all_areas_tool() -> List[str]:
    """Return every geographic area stored in the database.

    Returns:
        List[str]: Sorted list of all geographic area names.
    """

    return list_all_areas()


@_make_tool
def list_areas_by_region_tool(region: str) -> List[str]:
    """Return area names that belong to the supplied high-level region code.

    Args:
        region: Region identifier such as "US", "CA" or "INTL".

    Returns:
        List[str]: Alphabetically sorted list of matching area names.
    """

    return list_areas_by_region(region)


@_make_tool
def list_available_products_tool() -> List[str]:
    """Return all product codes present in the database.

    Returns:
        List[str]: Codes like "oil", "gas", "ngl".
    """

    return list_available_products()


@_make_tool
def get_product_description_tool(product_code: str) -> str:
    """Return a human-readable description for *product_code*.

    Args:
        product_code: Short code identifying the product (e.g. "oil").

    Returns:
        str: Description text for the requested product.
    """

    return get_product_description(product_code)


@_make_tool
def find_areas_with_product_for_year_tool(product_code: str, year: int) -> List[str]:
    """List areas that have a production-forecast entry for the given slice.

    Args:
        product_code: Product code, for example "oil".
        year: Four-digit calendar year (e.g. 2005).

    Returns:
        List[str]: Area names that contain at least one matching forecast row.
    """

    return find_areas_with_product_for_year(product_code, year)


@_make_tool
def get_forecast_volume_tool(area_name: str, product_code: str, year: int) -> float:
    """Return the forecast volume for (*area_name*, *product_code*, *year*).

    Args:
        area_name: Exact geographic area name stored in the DB.
        product_code: Product code such as "oil".
        year: Calendar year (e.g. 2005).

    Returns:
        float: Forecast volume.  For oil the unit is *mmbbls*.
    """

    return get_forecast_volume(area_name, product_code, year)


@_make_tool
def get_total_volume_for_product_year_tool(product_code: str, year: int) -> float:
    """Aggregate forecast volume across **all** areas for the given slice.

    Args:
        product_code: Product code – e.g. "oil".
        year: Calendar year of interest.

    Returns:
        float: Total forecast volume across every area.
    """

    return get_total_volume_for_product_year(product_code, year)


@_make_tool
def get_snapshot_id_tool(as_of_date: str) -> int:
    """Return the internal snapshot identifier for *as_of_date*.

    Args:
        as_of_date: Date string in ISO format, e.g. "2004-12-31".

    Returns:
        int: Numeric identifier that can be used to query reserve percentages.
    """

    return get_snapshot_id(as_of_date)


@_make_tool
def get_reserve_percentage_tool(snapshot_id: int, reserve_type: str) -> float:
    """Within *snapshot_id*, return the percentage associated with *reserve_type*.

    Args:
        snapshot_id: Identifier obtained with :pyfunc:`get_snapshot_id_tool`.
        reserve_type: Reserve category such as "proved" or "probable".

    Returns:
        float: Percentage value between 0 and 100.
    """

    return get_reserve_percentage(snapshot_id, reserve_type)


@_make_tool
def get_reserve_percentage_direct_tool(reserve_type: str, *, as_of_date: str) -> float:
    """Convenience helper that combines snapshot lookup & percentage fetch.

    Args:
        reserve_type: Reserve category (e.g. "proved").
        as_of_date: ISO date for the reserve snapshot, e.g. "2004-12-31".

    Returns:
        float: Percentage value between 0 and 100 representing *reserve_type*.
    """

    return get_reserve_percentage_direct(reserve_type, as_of_date=as_of_date)


@_make_tool
def list_high_production_areas_tool(threshold: float, product_code: str, year: int) -> List[str]:
    """Return areas whose forecast volume exceeds *threshold* for the slice.

    Args:
        threshold: Minimum volume a record must exceed to qualify.
        product_code: Product code, e.g. "oil".
        year: Calendar year.

    Returns:
        List[str]: Area names with volume strictly greater than *threshold*.
    """

    return list_high_production_areas(threshold, product_code, year)


@_make_tool
def get_region_total_tool(region: str, product_code: str, year: int) -> float:
    """Return total forecast volume for (*region*, *product_code*, *year*).

    Args:
        region: Region code such as "US", "CA" or "INTL".
        product_code: Product code (e.g. "oil").
        year: Four-digit year.

    Returns:
        float: Sum of forecast volumes over all areas within *region*.
    """

    return get_region_total(region, product_code, year)

###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_all_areas_tool,
    list_areas_by_region_tool,
    list_available_products_tool,
    get_product_description_tool,
    find_areas_with_product_for_year_tool,
    get_forecast_volume_tool,
    get_total_volume_for_product_year_tool,
    get_snapshot_id_tool,
    get_reserve_percentage_tool,
    get_reserve_percentage_direct_tool,
    list_high_production_areas_tool,
    get_region_total_tool,
]
