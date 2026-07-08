from __future__ import annotations

"""tool_proxy.py – wraps the business-logic helpers found in
``tools_augmented.py`` with the ``@tool`` decorator provided by the
*smolagents* library so they can be invoked by an LLM agent.

Each wrapper *must* contain a fully-specified Google-style docstring so that
`smolagents` can parse the signature and automatically derive a JSON schema
for tool calling.  Previous versions were missing argument descriptions which
caused `DocstringParsingException`s.  This file fixes that issue.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying pure-python helper functions that do the real work.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_aliases_for_year,
    resolve_alias_to_category,
    list_years_for_category,
    get_receivable_value,
    compute_ratio,
    # ---- optional / exploratory ----
    list_asset_classes,
    get_top_n_receivables,
    convert_millions_to_billions,
)

###############################################################################
# Primary tools – necessary to solve the stated task
###############################################################################


@_make_tool
def list_aliases_for_year_tool(year: int) -> List[str]:
    """Return every alias used for derivative categories in *year*.

    Args:
        year: Fiscal year (e.g. ``2016``).

    Returns:
        A list of alias strings, for example ``["FX", "Rates", ...]``.
    """

    return list_aliases_for_year(year)


@_make_tool
def resolve_alias_to_category_tool(alias: str, year: int) -> str:
    """Convert a year-specific alias into its canonical category name.

    Args:
        alias: Short alias such as ``"FX"``.
        year: Fiscal year the alias applies to.

    Returns:
        The canonical derivative category name (e.g. ``"Foreign Exchange"``).
    """

    return resolve_alias_to_category(alias, year)


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List all years for which data exists for the given derivative category.

    Args:
        category_name: Canonical category name (case-insensitive).

    Returns:
        A sorted list of fiscal years, e.g. ``[2014, 2015, 2016]``.
    """

    return list_years_for_category(category_name)


@_make_tool
def get_receivable_value_tool(
    category_name: str,
    year: int,
    currency: str = "USD",
) -> float:
    """Fetch the net derivative receivable value for a category & year.

    Args:
        category_name: Canonical derivative category name.
        year: Fiscal year of interest.
        currency: ISO currency code to filter on (default ``"USD"``).

    Returns:
        The receivable amount expressed in *millions* of the requested
        currency.
    """

    return get_receivable_value(category_name, year, currency)


@_make_tool
def compute_ratio_tool(
    numerator: float,
    denominator: float,
    decimals: int = 2,
) -> float:
    """Compute and round ``numerator / denominator``.

    Args:
        numerator: Value that appears in the numerator.
        denominator: Value that appears in the denominator.
        decimals: Number of decimal places to round the result to (default 2).

    Returns:
        The rounded ratio.
    """

    return compute_ratio(numerator, denominator, decimals)

###############################################################################
# Supplementary / exploratory tools – not required for the optimal plan
###############################################################################


@_make_tool
def list_asset_classes_tool() -> List[str]:
    """Return every distinct asset-class bucket present in the dataset.

    Args:
        None

    Returns:
        A list of asset-class strings such as ``["Credit", "FX", "Rates"]``.
    """

    return list_asset_classes()


@_make_tool
def get_top_n_receivables_tool(year: int, n: int = 5) -> List[Tuple[str, float]]:
    """Return the *n* categories with the highest receivables for *year*.

    Args:
        year: Fiscal year (e.g. ``2016``).
        n: Number of top entries to return (default 5).

    Returns:
        A list of tuples ``(category_name, receivable_value_million)`` ordered
        by value descending.
    """

    return get_top_n_receivables(year, n)


@_make_tool
def convert_millions_to_billions_tool(amount_million: float, decimals: int = 3) -> float:
    """Convert a monetary amount from millions to billions.

    Args:
        amount_million: Amount expressed in millions.
        decimals: Decimal places for rounding (default 3).

    Returns:
        The amount expressed in billions, rounded to the requested precision.
    """

    return convert_millions_to_billions(amount_million, decimals)

###############################################################################
# Public collection imported by `agent_runner.py`
###############################################################################

TOOLS = [
    # Core helpers
    list_aliases_for_year_tool,
    resolve_alias_to_category_tool,
    list_years_for_category_tool,
    get_receivable_value_tool,
    compute_ratio_tool,
    # Optional extras
    list_asset_classes_tool,
    get_top_n_receivables_tool,
    convert_millions_to_billions_tool,
]
