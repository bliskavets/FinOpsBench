from __future__ import annotations

"""tool_proxy.py
Wrap every primitive helper from tools_augmented.py with the
`@smolagents.tools.tool` decorator **and** supply *fully-specified* docstrings
that satisfy *smolagents* strict JSON-schema extraction rules.

`agent_runner.py` merely executes:

    from tool_proxy import TOOLS

Therefore we expose a single public variable – `TOOLS` – that contains every
wrapped tool function.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_categories,
    list_all_regions,
    list_all_years,
    get_category_id_by_name,
    get_region_id,
    get_year_id,
    get_reserve_amount,
    get_average_revision_due_to_price,
    compute_percentage,
)

###############################################################################
# Core wrappers – each underlying helper becomes a first-class *tool* function
###############################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every reserve-change *category name* present in the database.

    Args:
    Returns:
        A list containing every category label (e.g. "extensions_and_discoveries").
    """
    return list_all_categories()


@_make_tool
def list_all_regions_tool() -> List[str]:
    """Return every geographic *region label* present in the database.

    Args:
    Returns:
        A list with region labels such as "u.s.", "canada", and "total".
    """
    return list_all_regions()


@_make_tool
def list_all_years_tool() -> List[int]:
    """Return every *calendar year* for which at least one reserve record exists.

    Args:
    Returns:
        A list of four-digit years (e.g. 2014).
    """
    return list_all_years()


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Translate a human-readable *category name* into its internal surrogate ID.

    Args:
        category_name: Category label such as "proved_undeveloped_reserves".

    Returns:
        Integer surrogate key corresponding to the supplied category.
    """
    return get_category_id_by_name(category_name)


@_make_tool
def get_region_id_tool(region_name: str) -> int:
    """Translate a geographic *region label* into its internal ID.

    Args:
        region_name: Region label (e.g. "total" or "u.s.").

    Returns:
        Integer surrogate key for the region.
    """
    return get_region_id(region_name)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar *year* into its internal ID.

    Args:
        year: Four-digit calendar year (e.g. 2014).

    Returns:
        Integer surrogate key for the year.
    """
    return get_year_id(year)


@_make_tool
def get_reserve_amount_tool(year_id: int, category_id: int, region_id: int) -> float:
    """Return the reserve *amount* (in mmboe) for the supplied ID triple.

    Args:
        year_id: Surrogate key obtained from `get_year_id_tool`.
        category_id: Surrogate key from `get_category_id_by_name_tool`.
        region_id: Surrogate key from `get_region_id_tool`.

    Returns:
        Reserve amount expressed in million barrels of oil equivalent (mmboe).
    """
    return get_reserve_amount(year_id, category_id, region_id)


@_make_tool
def get_average_revision_due_to_price_tool(year: int, region: str = "total") -> float:
    """Return the *average* price-related revision for a given year & region.

    Args:
        year: Calendar year (e.g. 2014).
        region: Region label – defaults to "total".

    Returns:
        Average price-related revision amount in mmboe.
    """
    return get_average_revision_due_to_price(year, region)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float) -> float:
    """Compute a percentage as `(numerator / denominator) * 100`.

    Args:
        numerator: The value that will form the *top* of the fraction.
        denominator: The value that will form the *bottom* of the fraction. Must be non-zero.

    Returns:
        The percentage value (e.g. 12.5 represents 12.5%).
    """
    return compute_percentage(numerator, denominator)

###############################################################################
# Aggregate list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_all_categories_tool,
    list_all_regions_tool,
    list_all_years_tool,
    get_category_id_by_name_tool,
    get_region_id_tool,
    get_year_id_tool,
    get_reserve_amount_tool,
    get_average_revision_due_to_price_tool,
    compute_percentage_tool,
]
