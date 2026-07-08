from __future__ import annotations

"""tool_proxy.py – Exposes all domain-specific helpers contained in
*tools_augmented.py* as *smolagents* tools.

Each helper is wrapped with the ``@tool`` decorator so that *smolagents* can
introspect its signature and docstring and then cast it to an internal
``Tool`` object.  The list named ``TOOLS`` – imported by *agent_runner.py* –
contains every decorated callable in the exact order expected by the
reference plan (plus an irrelevant decoy helper for noise).
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the “raw” helper functions (no smolagents dependency) ---------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_valuations_by_category,
    search_valuation_descriptions,
    get_valuation_amount_millions,
    list_equity_unit_snapshots,
    get_units_outstanding_by_registry,
    list_assets_by_segment,
    search_asset_descriptions,
    get_asset_book_value_millions,
    get_quarterly_kpi_value,  # ← deliberate decoy – still surfaced as a tool
)

###############################################################################
# Wrapper functions – each decorated with @_make_tool so that smolagents      #
# converts it to a Tool object.                                               #
###############################################################################


@_make_tool
def list_valuations_by_category_tool(category: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Return valuation identifiers belonging to the specified *asset category*.

    Args:
        category: The asset category to filter on – common examples are
            ``"equity"``, ``"debt"`` or ``"intangible"``.

    Returns:
        A list of tuples ``(valuation_id, description)`` ordered by
        ``valuation_id``.
    """

    return list_valuations_by_category(category)


@_make_tool
def search_valuation_descriptions_tool(keyword: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Perform a case-insensitive LIKE search over ``valuations.description``.

    Args:
        keyword: Sub-string to search for inside the *description* column.

    Returns:
        A list of tuples ``(valuation_id, description)`` whose *description*
        contains the supplied *keyword*.
    """

    return search_valuation_descriptions(keyword)


@_make_tool
def get_valuation_amount_millions_tool(valuation_id: int) -> float:
    """Retrieve the monetary amount of a valuation record.

    Args:
        valuation_id: Primary-key value from the ``valuations`` table.

    Returns:
        The numeric amount **normalised to millions of USD** regardless of the
        original storage scale ("million"/"thousand").
    """

    return get_valuation_amount_millions(valuation_id)


@_make_tool
def list_equity_unit_snapshots_tool(
    share_class: str,
    status: Optional[str] = None,
) -> List[Tuple[int, int, str]]:  # type: ignore[type-var]
    """List registry snapshots for a given equity *share class*.

    Args:
        share_class: The equity class to query, e.g. ``"Common"``.
        status:      Optional status filter such as ``"active"`` or
            ``"historical"``.  If *None*, snapshots of any status are
            returned.

    Returns:
        A list of tuples ``(registry_id, units_outstanding, effective_date)``
        ordered by ``effective_date`` descending (most recent first).
    """

    return list_equity_unit_snapshots(share_class, status)


@_make_tool
def get_units_outstanding_by_registry_tool(registry_id: int) -> int:
    """Return the unit count stored in a specific equity registry snapshot.

    Args:
        registry_id: Primary-key value of the desired snapshot row.

    Returns:
        The integer number of units outstanding recorded in that snapshot.
    """

    return get_units_outstanding_by_registry(registry_id)


@_make_tool
def list_assets_by_segment_tool(segment: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Return the fixed-asset identifiers that belong to the given *segment*.

    Args:
        segment: Name of the business segment, e.g. ``"Refining"`` or
            ``"Discontinued Operations"``.

    Returns:
        A list of tuples ``(asset_id, description)`` ordered by ``asset_id``.
    """

    return list_assets_by_segment(segment)


@_make_tool
def search_asset_descriptions_tool(keyword: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Free-text search within ``assets_detail.description``.

    Args:
        keyword: Case-insensitive substring to look for inside the description.

    Returns:
        A list of tuples ``(asset_id, description)`` whose *description*
        contains the supplied *keyword*.
    """

    return search_asset_descriptions(keyword)


@_make_tool
def get_asset_book_value_millions_tool(asset_id: int) -> float:
    """Obtain the book value of a fixed asset.

    Args:
        asset_id: Primary-key value from the ``assets_detail`` table.

    Returns:
        The ``book_value_mm`` figure expressed in **millions of USD**.
    """

    return get_asset_book_value_millions(asset_id)


# ---------------------------------------------------------------------------
# Noise / distraction tool – not necessary for the optimal reasoning chain
# but included to maintain parity with the available toolset.
# ---------------------------------------------------------------------------


@_make_tool
def get_quarterly_kpi_value_tool(fiscal_quarter: str, kpi_name: str) -> float:
    """Return a miscellaneous quarterly KPI value (decoy).

    Args:
        fiscal_quarter: Fiscal quarter identifier in the form ``"YYYY-QX"``.
        kpi_name:       Name of the KPI to retrieve (e.g. ``"EBITDA"``).

    Returns:
        The numeric KPI value for the requested quarter/name pair.
    """

    return get_quarterly_kpi_value(fiscal_quarter, kpi_name)


###############################################################################
# Public export expected by *agent_runner.py* --------------------------------#
###############################################################################

TOOLS = [
    list_valuations_by_category_tool,
    search_valuation_descriptions_tool,
    get_valuation_amount_millions_tool,
    list_equity_unit_snapshots_tool,
    get_units_outstanding_by_registry_tool,
    list_assets_by_segment_tool,
    search_asset_descriptions_tool,
    get_asset_book_value_millions_tool,
    get_quarterly_kpi_value_tool,  # ← decoy
]