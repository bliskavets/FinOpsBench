from __future__ import annotations

"""tool_proxy.py – exposes the finance-domain helper functions located in
`tools_augmented.py` as *smolagents* Tool objects that can be consumed by
`agent_runner.py`.

Every wrapper function **must** have a fully-specified Google-style docstring
that documents *all* parameters; otherwise `smolagents.tools.tool` will raise
`DocstringParsingException`.  The earlier version was missing such detailed
argument descriptions for a few tools – those omissions are fixed below.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helper imports (they touch the SQLite database directly)
# ---------------------------------------------------------------------------
from tools_augmented import (
    compute_percentage_change as _compute_percentage_change,
    get_aro_amount as _get_aro_amount,
    get_aro_amounts_for_year as _get_aro_amounts_for_year,
    list_available_fiscal_years as _list_available_fiscal_years,
    list_liability_categories as _list_liability_categories,  # distraction
    list_reference_points as _list_reference_points,
    list_versions_for_year as _list_versions_for_year,
    get_other_liability_amount as _get_other_liability_amount,  # distraction
)

###############################################################################
# Wrapper functions – each decorated with @_make_tool
###############################################################################

@_make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:  # noqa: D401
    """Return the percentage change from *start_value* to *end_value*.

    Formula::
        (end_value − start_value) / start_value × 100

    Args:
        start_value: Numeric value at the beginning of the period.
        end_value:   Numeric value at the end of the period.

    Returns:
        Percentage change expressed as a float.  A **negative** result
        therefore represents a decrease.
    """
    return _compute_percentage_change(start_value, end_value)


@_make_tool
def get_aro_amount_tool(year: int, reference_point: str, version: str) -> float:  # noqa: D401
    """Retrieve a single Asset-Retirement-Obligation (ARO) balance.

    Args:
        year:            Fiscal year to query (e.g. ``2008``).
        reference_point: ``"SOY"`` (start-of-year) or ``"EOY"`` (end-of-year).
        version:         Data version such as ``"audited"`` or ``"prelim"``.

    Returns:
        The requested ARO balance in millions of USD.
    """
    return _get_aro_amount(year, reference_point, version)


@_make_tool
def get_aro_amounts_for_year_tool(year: int, version: str) -> Dict[str, float]:  # noqa: D401
    """Return both SOY and EOY ARO balances for *year*/*version*.

    Args:
        year:    Fiscal year of interest.
        version: Data version string (case-insensitive).

    Returns:
        A mapping ``{"SOY": value, "EOY": value}`` with values expressed in
        millions of USD.
    """
    return _get_aro_amounts_for_year(year, version)


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:  # noqa: D401
    """List every fiscal year that contains *any* ARO data.

    Args:
        None

    Returns:
        A sorted list of fiscal-year integers, e.g. ``[2007, 2008, 2009]``.
    """
    return _list_available_fiscal_years()


@_make_tool
def list_liability_categories_tool() -> List[str]:  # noqa: D401
    """Return the names of *other* liability categories (distraction tool).

    Args:
        None

    Returns:
        A list of liability-category names.  This information is **not** needed
        for the ARO task but is exposed to enlarge the tool space.
    """
    return _list_liability_categories()


@_make_tool
def list_reference_points_tool(year: int, version: str) -> List[str]:  # noqa: D401
    """List reference-point codes (e.g. ``SOY``, ``EOY``) for *year*/*version*.

    Args:
        year:    Fiscal year whose reference points should be inspected.
        version: Data version string such as ``"audited"`` or ``"prelim"``.

    Returns:
        A list of reference-point codes available for the specified
        (year, version) tuple.
    """
    return _list_reference_points(year, version)


@_make_tool
def list_versions_for_year_tool(year: int) -> List[str]:  # noqa: D401
    """Return every data *version* stored for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of strings such as ``["audited", "prelim"]``.
    """
    return _list_versions_for_year(year)


@_make_tool
def get_other_liability_amount_tool(year: int, category: str, reference_point: str) -> float:  # noqa: D401
    """Retrieve the balance of a *non-ARO* liability (pure distraction).

    Args:
        year:            Fiscal year to query.
        category:        Name of the liability category (exact match).
        reference_point: Either ``"SOY"`` or ``"EOY"``.

    Returns:
        The requested liability balance in millions of USD.
    """
    return _get_other_liability_amount(year, category, reference_point)

###############################################################################
# Public list imported by `agent_runner.py`
###############################################################################

TOOLS = [
    compute_percentage_change_tool,
    get_aro_amount_tool,
    get_aro_amounts_for_year_tool,
    list_available_fiscal_years_tool,
    list_liability_categories_tool,      # deliberately included as noise
    list_reference_points_tool,
    list_versions_for_year_tool,
    get_other_liability_amount_tool,     # deliberately included as noise
]
