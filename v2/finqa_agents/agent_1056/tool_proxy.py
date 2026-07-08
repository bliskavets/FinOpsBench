from __future__ import annotations

"""Proxy layer that exposes the domain-specific helper functions contained in
`tools_augmented.py` as *smolagents* tools so that they can be consumed by
`agent_runner.py`.

Every public wrapper is decorated with `@_make_tool`, which turns a plain
Python callable into a `smolagents.Tool` instance.  The *smolagents* library
parses a tool’s type-hints **and** its docstring to build the JSON schema that
is sent to the LLM.  Therefore **each docstring must describe every argument
explicitly** – otherwise a `DocstringParsingException` is raised (which is what
happened in the previous version).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_asset_id,
    get_useful_life_years,
    compute_yearly_amortization_rate,
    format_rate_as_percentage,
    list_asset_ids_by_category,
    get_asset_name,
    list_assets_with_useful_life_between,
    get_random_financial_ratio,
)

###############################################################################
# Task-critical tools                                                         #
###############################################################################


@_make_tool
def get_asset_id_tool(asset_name: str) -> int:  # noqa: D401
    """Return the internal database identifier (*asset_id*) for an asset.

    Args:
        asset_name: The plain-English name of the asset (case-insensitive),
            e.g. "trademarks" or "purchased technology".

    Returns:
        Integer primary key (*asset_id*) that uniquely identifies the asset in
        the SQLite database.
    """

    return get_asset_id(asset_name)


@_make_tool
def get_useful_life_years_tool(asset_id: int) -> float:  # noqa: D401
    """Fetch the weighted-average useful life (in years) for a given asset.

    Args:
        asset_id: Integer primary key of the asset whose useful life is being
            requested.

    Returns:
        Useful life expressed in years as a ``float``.  Assets with an
        indefinite life return **0.0**.
    """

    return get_useful_life_years(asset_id)


@_make_tool
def compute_yearly_amortization_rate_tool(useful_life_years: float) -> float:  # noqa: D401
    """Convert useful life (years) into a straight-line amortisation rate.

    Args:
        useful_life_years: Finite useful life expressed in *years* (> 0).

    Returns:
        Annual amortisation rate as a decimal fraction – e.g. ``0.125`` for
        12.5 %.
    """

    return compute_yearly_amortization_rate(useful_life_years)


@_make_tool
def format_rate_as_percentage_tool(rate: float, decimals: int = 1) -> str:  # noqa: D401
    """Format a decimal rate into a human-readable percentage string.

    Args:
        rate: Amortisation rate expressed as a decimal fraction (e.g. 0.125).
        decimals: Number of decimal places to show in the formatted result.

    Returns:
        Percentage string without superfluous trailing zeros, e.g. "12.5%" or
        "20%".
    """

    return format_rate_as_percentage(rate, decimals)


###############################################################################
# Supplementary / exploratory tools – not required for the optimal solution  #
###############################################################################


@_make_tool
def list_asset_ids_by_category_tool(category_name: str) -> List[int]:  # noqa: D401
    """List the IDs of all assets that belong to a given high-level category.

    Args:
        category_name: Category label such as "Intangible", "Tangible", etc.
            The comparison is case-insensitive.

    Returns:
        List of integer *asset_id* values that fall under the specified
        category.
    """

    return list_asset_ids_by_category(category_name)


@_make_tool
def get_asset_name_tool(asset_id: int) -> str:  # noqa: D401
    """Return the plain-English name corresponding to an *asset_id*.

    Args:
        asset_id: Integer primary key of the asset.

    Returns:
        Asset name as stored in the database.
    """

    return get_asset_name(asset_id)


@_make_tool
def list_assets_with_useful_life_between_tool(min_years: float, max_years: float) -> List[str]:  # noqa: D401
    """Return asset names whose useful life falls within the given interval.

    Args:
        min_years: Lower bound of the useful-life interval (inclusive).
        max_years: Upper bound of the useful-life interval (inclusive).

    Returns:
        List of asset names whose useful life is between *min_years* and
        *max_years*.
    """

    return list_assets_with_useful_life_between(min_years, max_years)


@_make_tool
def get_random_financial_ratio_tool(asset_name: str) -> float:  # noqa: D401
    """Return a random (dummy) financial ratio for the supplied asset.

    Args:
        asset_name: Plain-English name of the asset.

    Returns:
        A pseudo-random floating-point value between roughly 0.1 and 2.0.  This
        tool is included purely as a distractor and is irrelevant to the core
        task.
    """

    return get_random_financial_ratio(asset_name)


###############################################################################
# Public collection consumed by *agent_runner.py*                            #
###############################################################################

TOOLS = [
    get_asset_id_tool,
    get_useful_life_years_tool,
    compute_yearly_amortization_rate_tool,
    format_rate_as_percentage_tool,
    list_asset_ids_by_category_tool,
    get_asset_name_tool,
    list_assets_with_useful_life_between_tool,
    get_random_financial_ratio_tool,
]
