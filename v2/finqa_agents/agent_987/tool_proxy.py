from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A very thin wrapper layer that exposes the *actual* domain-specific helper
functions located in ``tools_augmented.py`` as *smolagents* compatible tools.

The :pymod:`agent_runner.py` script expects a module-level variable
``TOOLS`` which contains an **ordered** list of ``Tool`` objects created via
``@smolagents.tools.tool``.  Each wrapper here does exactly one thing:
delegate its work to the corresponding function in *tools_augmented.py*.

The *smolagents* library is *strict* about docstrings: every parameter must be
listed under an ``Args:`` section; otherwise JSON-schema generation fails.
Consequently, each wrapper below includes a fully-specified docstring.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *real* business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_risk_measures,
    get_risk_measure_id,
    list_asset_categories,
    get_asset_category_id,
    list_years_with_data,
    get_market_risk_amount_by_ids,
    get_total_risk_for_year_and_measure,
    get_risk_time_series,
    get_random_finance_fact,
)

###############################################################################
# Wrapper functions – one per underlying helper                              #
###############################################################################


@_make_tool
def list_risk_measures_tool() -> List[str]:
    """Return every distinct risk-measure name present in the database.

    Returns:
        Alphabetically-sorted list of risk-measure names (e.g. ``["10pct_decline", "99VaR", …]``).
    """

    return list_risk_measures()


@_make_tool
def get_risk_measure_id_tool(measure_name: str) -> Optional[int]:
    """Resolve *measure_name* (e.g. ``"10pct_decline"``) to its internal ID.

    Args:
        measure_name: Human-readable risk-measure name.
    Returns:
        Primary-key identifier for the risk measure, or ``None`` if not found.
    """

    return get_risk_measure_id(measure_name)


@_make_tool
def list_asset_categories_tool() -> List[str]:
    """List all available asset-category names (e.g. Debt, Equity).

    Returns:
        Alphabetically-sorted list of asset-category names.
    """

    return list_asset_categories()


@_make_tool
def get_asset_category_id_tool(category_name: str) -> Optional[int]:
    """Resolve *category_name* (e.g. ``"Debt"``) to its internal ID.

    Args:
        category_name: Asset-category name (case-insensitive).
    Returns:
        Primary-key identifier or ``None`` if the name does not exist.
    """

    return get_asset_category_id(category_name)


@_make_tool
def list_years_with_data_tool() -> List[int]:
    """Return every calendar year for which any market-risk data exist.

    Returns:
        Sorted list of integer years present in the database.
    """

    return list_years_with_data()


@_make_tool
def get_market_risk_amount_by_ids_tool(
    category_id: int,
    year: int,
    risk_measure_id: int,
) -> Optional[float]:
    """Fetch the market-risk amount (in millions) for a specific DB triple.

    Args:
        category_id: Numeric ID for the asset category.
        year: Calendar year (e.g. ``2018``).
        risk_measure_id: Numeric ID for the risk measure.
    Returns:
        Numeric amount (USD *millions*) or ``None`` if the row is missing.
    """

    return get_market_risk_amount_by_ids(
        category_id=category_id, year=year, risk_measure_id=risk_measure_id
    )


@_make_tool
def get_total_risk_for_year_and_measure_tool(year: int, measure_name: str) -> Optional[float]:
    """Return the *Total* category amount for a given year and risk measure.

    Args:
        year: Calendar year whose *Total* market-risk amount is requested.
        measure_name: Human-readable risk-measure name (e.g. ``"10pct_decline"``).
    Returns:
        Market-risk amount (USD *millions*) for the "Total" category, or ``None``
        if the row does not exist.
    """

    return get_total_risk_for_year_and_measure(year, measure_name)


@_make_tool
def get_risk_time_series_tool(category_name: str, measure_name: str) -> List[Tuple[int, float]]:
    """Return a list of ``(year, amount)`` pairs for the given parameters.

    Args:
        category_name: Asset-category name (e.g. ``"Equity"``).
        measure_name: Risk-measure name (e.g. ``"10pct_decline"``).
    Returns:
        Sorted list of tuples ``(year, amount_millions)`` covering all years
        present in the database for the specified category/measure pair.
    """

    return get_risk_time_series(category_name, measure_name)


@_make_tool
def get_random_finance_fact_tool(seed: Optional[int] = None) -> str:
    """Return a random (or seeded) finance trivia factoid.

    Args:
        seed: Optional integer to make the random choice deterministic.
    Returns:
        A short finance-related fact string.
    """

    return get_random_finance_fact(seed)


###############################################################################
# Public export – ordered list of tool objects                               #
###############################################################################

TOOLS = [
    list_risk_measures_tool,
    get_risk_measure_id_tool,
    list_asset_categories_tool,
    get_asset_category_id_tool,
    list_years_with_data_tool,
    get_market_risk_amount_by_ids_tool,
    get_total_risk_for_year_and_measure_tool,
    get_risk_time_series_tool,
    get_random_finance_fact_tool,
]
